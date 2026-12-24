"""贴吧的五个只读接口，带缓存。

请求字段移植自 TiebaPure-iOS 的 TiebaRequestBuilder.swift、TiebaAPI.swift 和
TiebaSearchAPI.swift（GPL-3.0），去掉了所有和登录有关的字段。
"""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncIterator, Callable, Hashable
from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import quote
from weakref import WeakValueDictionary

import anyio
from google.protobuf.message import Message

from ._proto.CommonRequest_pb2 import CommonRequest
from ._proto.PbFloorRequest_pb2 import PbFloorRequest
from ._proto.PbPageRequest_pb2 import PbPageRequest
from .cache import TTLCache
from .errors import ApiFailure, Blocked, NotFound
from .models import ForumPage, ForumSearch, ReplyPage, SearchPage, ThreadPage
from .parsing import (
    REPLY_PREVIEW,
    parse_forum_page,
    parse_forum_search,
    parse_reply_page,
    parse_search,
    parse_thread_page,
)
from .signing import signed_form
from .transport import Transport

WEB = "https://tieba.baidu.com"
APP = "https://c.tieba.baidu.com"

CLIENT_VERSION = "12.52.1.0"
MINI_VERSION = "7.2.0.0"
USER_AGENT = f"tieba/{CLIENT_VERSION}"

PAGE_CACHE_SECONDS = 180
FORUM_NAME_CACHE_SECONDS = 3600

SearchSort = Literal["relevance", "newest", "oldest"]
SearchTarget = Literal["threads", "replies"]
ForumSort = Literal["reply_time", "publish_time", "featured"]
# 读帖接口自己的顺序。最新回复不在这里：接口的倒序只把当前这一页倒过来，要由上层从末页往前读。
ThreadOrder = Literal["oldest", "hot"]

_SEARCH_SORT = {"relevance": "2", "newest": "5", "oldest": "0"}
_FORUM_SORT = {"reply_time": "0", "publish_time": "1", "featured": "-1"}
_THREAD_ORDER = {"oldest": 0, "hot": 2}

_BOUNDARY = "--------7da3d81520810*"


class TiebaClient:
    def __init__(self, transport: Transport, *, clock: Callable[[], float] = time.monotonic) -> None:
        self._transport = transport
        # 随机生成，只在进程里用，不写磁盘。
        self._client_id = str(uuid.uuid4())
        self._mini_cuid = f"{self._client_id.upper()}|000000000000000"
        self._searches: TTLCache[SearchPage] = TTLCache(ttl=PAGE_CACHE_SECONDS, max_entries=64, clock=clock)
        self._forum_searches: TTLCache[ForumSearch] = TTLCache(ttl=PAGE_CACHE_SECONDS, max_entries=32, clock=clock)
        self._forum_pages: TTLCache[ForumPage] = TTLCache(ttl=PAGE_CACHE_SECONDS, max_entries=32, clock=clock)
        self._forum_names: TTLCache[str] = TTLCache(ttl=FORUM_NAME_CACHE_SECONDS, max_entries=256, clock=clock)
        self._thread_pages: TTLCache[ThreadPage] = TTLCache(ttl=PAGE_CACHE_SECONDS, max_entries=64, clock=clock)
        self._reply_pages: TTLCache[ReplyPage] = TTLCache(ttl=PAGE_CACHE_SECONDS, max_entries=64, clock=clock)
        self._locks: WeakValueDictionary[Hashable, anyio.Lock] = WeakValueDictionary()

    @asynccontextmanager
    async def _one_at_a_time(self, *key: Hashable) -> AsyncIterator[None]:
        """AI 常常并行调用工具。同样的请求只发一份，后来的等前一个做完，直接用缓存。"""
        lock = self._locks.setdefault(key, anyio.Lock())
        async with lock:
            try:
                yield
            except Blocked:
                self._transport.cool_down()
                raise

    # ---- 搜帖 ----

    async def search(
        self, keyword: str, *, forum: str | None, sort: SearchSort, target: SearchTarget, page: int
    ) -> SearchPage:
        """`forum` 必须是准确的吧名，见 `resolve_forum`。"""
        key = (keyword, forum, sort, target, page)
        async with self._one_at_a_time("search", key):
            if (cached := self._searches.get(key)) is not None:
                return cached
            params = {"word": keyword, "pn": str(page), "st": _SEARCH_SORT[sort]}
            if forum is None:
                params |= {"tt": "2", "ct": "1", "cv": "99.9.101"}
                referer = f"{WEB}/mo/q/hybrid/search?keyword={quote(keyword, safe='')}"
            else:
                # tt：1 只要主题帖，3 只要回复。2 会在两套结果之间随机切换，不用。
                tt = "3" if target == "replies" else "1"
                params |= {"tt": tt, "ct": "2", "cv": CLIENT_VERSION, "fname": forum, "rn": "30"}
                referer = f"{WEB}/mo/q/hybrid-usergrow-search/searchGlobal?entryPage=frs"
                referer += f"&forumName={quote(forum, safe='')}"
            body = await self._transport.get(
                f"{WEB}/mo/q/search/thread", params=params, headers=self._search_headers(referer)
            )
            result = parse_search(body, page=page)
            self._searches.set(key, result)
            return result

    def cached_search(
        self, keyword: str, *, forum: str | None, sort: SearchSort, target: SearchTarget, page: int
    ) -> SearchPage | None:
        return self._searches.get((keyword, forum, sort, target, page))

    # ---- 找吧 ----

    async def search_forums(self, keyword: str) -> ForumSearch:
        async with self._one_at_a_time("forums", keyword):
            if (cached := self._forum_searches.get(keyword)) is not None:
                return cached
            referer = f"{WEB}/mo/q/hybrid/search?keyword={quote(keyword, safe='')}"
            body = await self._transport.get(
                f"{WEB}/mo/q/search/forum",
                params={"word": keyword, "pn": "1"},
                headers=self._search_headers(referer),
            )
            result = parse_forum_search(body)
            self._forum_searches.set(keyword, result)
            return result

    # ---- 吧内列表 ----

    async def forum_page(self, forum: str, *, sort: ForumSort, page: int) -> ForumPage:
        """`forum` 原样传，接口自己会处理「吧」字后缀，用返回的 `forum.name` 当准确吧名。"""
        async with self._one_at_a_time("forum", forum, sort, page):
            if (cached := self.cached_forum_page(forum, sort=sort, page=page)) is not None:
                return cached
            fields = {
                "_client_id": self._client_id,
                "_client_type": "2",
                "_client_version": MINI_VERSION,
                "_os_version": "14",
                "_phone_imei": "000000000000000",
                "model": "Pixel",
                "cuid": self._mini_cuid,
                "cuid_galaxy2": self._mini_cuid,
                "from": "1021636m",
                "net_type": "1",
                "subapp_type": "mini",
                "timestamp": str(int(time.time() * 1000)),
                "kw": forum,
                "pn": str(page),
                "sort_type": _FORUM_SORT[sort],
                "q_type": "2",
                "st_type": "tb_forumlist",
                "with_group": "0",
                "rn": "20",
                "scr_dip": "3.0",
                "scr_h": "2400",
                "scr_w": "1080",
            }
            if sort == "featured":
                fields |= {"is_good": "1", "cid": "0"}
            body = await self._transport.post(
                f"{APP}/c/f/frs/page",
                content=signed_form(fields),
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": f"bdtb for Android {MINI_VERSION}",
                    "Cookie": "ka=open",
                    "cuid": self._mini_cuid,
                    "cuid_galaxy2": self._mini_cuid,
                },
            )
            try:
                result = parse_forum_page(body, page=page)
            except ApiFailure as error:
                if error.code == 3:
                    raise NotFound(
                        f"没有叫「{forum}」的吧。用 find_forums 按关键词找一下，再把准确的吧名传进来。"
                    ) from error
                if error.code == 340001:
                    raise NotFound(f"「{forum}」吧没有开放，看不了：{error.api_message}。换一个吧。") from error
                raise
            self._forum_names.set(forum, result.forum.name)
            self._forum_names.set(result.forum.name, result.forum.name)
            self._forum_pages.set((result.forum.name, sort, page), result)
            return result

    def cached_forum_page(self, forum: str, *, sort: ForumSort, page: int) -> ForumPage | None:
        return self._forum_pages.get((self._forum_names.get(forum) or forum, sort, page))

    async def resolve_forum(self, forum: str) -> str:
        """查出准确的吧名。吧内搜索不认「吧」字后缀，吧不存在时也不报错，所以搜之前先查一次。"""
        if (cached := self._forum_names.get(forum)) is not None:
            return cached
        return (await self.forum_page(forum, sort="reply_time", page=1)).forum.name

    # ---- 读帖 ----

    async def thread_page(self, thread_id: int, *, page: int, order: ThreadOrder, only_op: bool) -> ThreadPage:
        """页码越界时返回的是最后一页，用 `page` 和 `total_pages` 判断。"""
        key = (thread_id, order, only_op, page)
        async with self._one_at_a_time("thread", key):
            if (cached := self._thread_pages.get(key)) is not None:
                return cached
            result = await self._fetch_thread(thread_id, page=page, order=order, only_op=only_op)
            self._thread_pages.set((thread_id, order, only_op, result.page if result.posts else page), result)
            return result

    async def locate_post(self, thread_id: int, post_id: int, *, only_op: bool) -> ThreadPage:
        """从某一楼开始往后读一段。返回里的 `page` 是这一楼所在的页，另外附带主楼。"""
        key = (thread_id, "locate", only_op, post_id)
        async with self._one_at_a_time("thread", key):
            if (cached := self._thread_pages.get(key)) is not None:
                return cached
            result = await self._fetch_thread(thread_id, page=0, order="oldest", only_op=only_op, post_id=post_id)
            self._thread_pages.set(key, result)
            return result

    def cached_page_with(self, thread_id: int, post_id: int, *, only_op: bool) -> ThreadPage | None:
        """在缓存的正序整页里找某一楼。续读时多半能找到，不用再发请求。"""
        for key, page in self._thread_pages.items():
            if key[:3] == (thread_id, "oldest", only_op) and any(post.id == post_id for post in page.posts):
                return page
        return None

    async def _fetch_thread(
        self, thread_id: int, *, page: int, order: ThreadOrder, only_op: bool, post_id: int | None = None
    ) -> ThreadPage:
        request = PbPageRequest()
        data = request.data
        self._fill_common(data.common)
        data.kz = thread_id
        data.pn = page
        data.r = _THREAD_ORDER[order]
        data.lz = int(only_op)
        data.forum_id = 0
        data.mark = 0
        data.with_floor = 1
        data.floor_rn = REPLY_PREVIEW
        data.floor_sort_type = 1
        data.q_type = 2
        data.rn = 15
        data.source_type = 2
        data.scr_w = 1080
        data.scr_h = 2400
        data.scr_dip = 3
        if post_id is not None:
            data.pid = post_id
        body = await self._post_protobuf(f"{WEB}/c/f/pb/page?cmd=302001&format=protobuf", request)
        try:
            return parse_thread_page(body, page=page)
        except ApiFailure as error:
            if post_id is not None and error.code == 1989002:
                raise NotFound(
                    f"帖子 {thread_id} 里找不到 pid={post_id} 这一楼，可能已被删除。"
                    f'去掉 pid，从头读：read_thread(thread="{thread_id}")'
                ) from error
            if error.code in (4, 350008):
                raise NotFound(f"帖子 {thread_id} 不存在或者已被删除，换一个帖子。") from error
            raise

    # ---- 楼中楼 ----

    async def reply_page(self, thread_id: int, post_id: int, *, page: int) -> ReplyPage:
        key = (thread_id, post_id, page)
        async with self._one_at_a_time("replies", key):
            if (cached := self._reply_pages.get(key)) is not None:
                return cached
            request = PbFloorRequest()
            data = request.data
            self._fill_common(data.common)
            data.kz = thread_id
            data.pid = post_id
            data.spid = 0
            data.pn = page
            data.forum_id = 0
            data.scr_w = 1080
            data.scr_h = 2400
            data.scr_dip = 3
            body = await self._post_protobuf(f"{WEB}/c/f/pb/floor?cmd=302002&format=protobuf", request)
            try:
                result = parse_reply_page(body, page=page)
            except ApiFailure as error:
                if error.code in (4, 29, 350008):
                    raise NotFound(
                        f"帖子 {thread_id} 里找不到 post_id={post_id} 这一楼，可能已被删除。"
                        f'post_id 要照抄 read_thread(thread="{thread_id}") 返回的数字。'
                    ) from error
                raise
            self._reply_pages.set(key, result)
            return result

    # ---- 公共部分 ----

    @staticmethod
    def _search_headers(referer: str) -> dict[str, str]:
        return {"User-Agent": f"{USER_AGENT} skin/default", "Referer": referer}

    def _fill_common(self, common: CommonRequest) -> None:
        values = {
            "_client_type": 2,
            "_client_version": CLIENT_VERSION,
            "_client_id": self._client_id,
            "cuid": self._client_id,
            "cuid_galaxy2": self._client_id,
            "from": "1020031h",
            "net_type": 1,
            "pversion": "1.0.3",
            "user_agent": USER_AGENT,
        }
        # from 是 Python 关键字，下划线开头的名字在类里会被改写，所以统一用 setattr。
        for name, value in values.items():
            setattr(common, name, value)

    async def _post_protobuf(self, url: str, request: Message) -> bytes:
        body = (
            f'--{_BOUNDARY}\r\nContent-Disposition: form-data; name="data"; filename="file"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode("ascii")
        body += request.SerializeToString() + f"\r\n--{_BOUNDARY}--\r\n".encode("ascii")
        return await self._transport.post(
            url,
            content=body,
            headers={"Content-Type": f"multipart/form-data; boundary={_BOUNDARY}", "User-Agent": USER_AGENT},
        )
