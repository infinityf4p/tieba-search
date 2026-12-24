"""假的贴吧，给测试用。

内容全是编的。行为照着真贴吧的来，那些坑也照样有：页码越界不报错、
热门排序没有楼号、只看楼主时定位会错位、楼中楼总数算上了被删的，等等。
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import count
from typing import Any
from urllib.parse import parse_qsl

import httpx2
from google.protobuf.message import Message

from tieba_search._proto.PbContent_pb2 import PbContent
from tieba_search._proto.PbFloorRequest_pb2 import PbFloorRequest
from tieba_search._proto.PbFloorResponse_pb2 import PbFloorResponse
from tieba_search._proto.PbPageRequest_pb2 import PbPageRequest
from tieba_search._proto.PbPageResponse_pb2 import PbPageResponse
from tieba_search._proto.Post_pb2 import Post as ProtoPost

FLOORS_PER_PAGE = 15
REPLIES_PER_PAGE = 30
THREADS_PER_PAGE = 20
# 2026-01-01 00:00 北京时间
START = 1_767_196_800

_user_ids: defaultdict[str, int] = defaultdict(count(101).__next__)


@dataclass
class FakePost:
    id: int
    floor: int
    author: str
    text: str = ""
    likes: int = 0
    replies: list[tuple[str, str]] = field(default_factory=list)
    # 总数里还算着、实际已经看不到的楼中楼。
    deleted_replies: int = 0
    folded: bool = False
    contents: list[PbContent] | None = None


@dataclass
class FakeThread:
    id: int
    title: str
    forum: str
    op: str
    posts: list[FakePost]

    @property
    def ids(self) -> list[int]:
        return [post.id for post in self.posts]


@dataclass
class FakeForum:
    id: int
    name: str
    threads: list[dict[str, Any]] = field(default_factory=list)
    featured: list[dict[str, Any]] = field(default_factory=list)


def text(value: str) -> PbContent:
    return PbContent(type=0, text=value)


def make_thread(
    thread_id: int = 7_000_000_001,
    *,
    floors: int = 40,
    title: str = "示例帖子",
    forum: str = "示例",
    op: str = "示例楼主",
    op_every: int = 5,
    body: Callable[[int], str] = lambda floor: f"这是 {floor} 楼的内容",
    replies: dict[int, int] | None = None,
) -> FakeThread:
    """第 1 楼和之后每隔 `op_every` 楼是楼主发的。`replies` 是「楼号：楼中楼条数」。"""
    posts = []
    for floor in range(1, floors + 1):
        posts.append(
            FakePost(
                id=thread_id * 1000 + floor,
                floor=floor,
                author=op if (floor - 1) % op_every == 0 else f"网友{floor}",
                text=body(floor),
                # 编一个和楼层顺序对不上的热度。
                likes=(floor * 7) % 23,
                replies=[
                    (f"路人{n}", f"{floor} 楼的第 {n} 条回复") for n in range(1, (replies or {}).get(floor, 0) + 1)
                ],
            )
        )
    return FakeThread(id=thread_id, title=title, forum=forum, op=op, posts=posts)


def thread_row(thread_id: int, title: str = "示例帖子", **extra: Any) -> dict[str, Any]:
    """吧内列表里的一条。"""
    return {
        "id": thread_id,
        "tid": thread_id,
        "title": title,
        "reply_num": 12,
        "view_num": 3456,
        "agree_num": 7,
        "create_time": START,
        "last_time_int": START + 3600,
        "author_id": _user_ids["列表作者"],
        "is_top": 0,
        "is_good": 0,
        "abstract": [{"type": 0, "text": f"{title}的摘要"}],
        "media": None,
    } | extra


def search_row(thread_id: int, title: str = "示例帖子", *, forum: str = "示例", **extra: Any) -> dict[str, Any]:
    """搜索结果里的一条主题帖。真实返回里 tid 是字符串，pid 是主楼的 id。"""
    return {
        "tid": str(thread_id),
        "pid": thread_id * 1000 + 1,
        "cid": "0",
        "type": 1,
        "title": title,
        "content": f"{title}的摘要",
        "time": START,
        "user": {"user_id": 101, "user_name": "raw_name", "show_nickname": "搜索作者"},
        "post_num": 9,
        "like_num": 3,
        "media": None,
        "forum_name": forum,
    } | extra


def reply_row(thread_id: int, post_id: int, *, comment_id: int = 0, title: str = "示例帖子") -> dict[str, Any]:
    """搜索结果里的一条回复；给了 `comment_id` 就是楼中楼。"""
    return search_row(
        thread_id,
        f"回复：{title}",
        type=3 if comment_id else 2,
        pid=str(post_id),
        cid=str(comment_id),
        content="命中的回复内容",
        post_num=0,
        main_post={"title": title, "content": "主楼内容", "tid": thread_id, "post_num": 25},
    )


def forum_row(name: str, *, members: int = 12_345, posts: int = 678, **extra: Any) -> dict[str, Any]:
    return {
        "forum_id": 1,
        "forum_name": name,
        "concern_num_ori": members,
        "post_num_ori": posts,
        "concern_num": "1W",
        "post_num": "678",
    } | extra


class FakeTieba:
    def __init__(self) -> None:
        self.threads: dict[int, FakeThread] = {}
        self.forums: dict[str, FakeForum] = {}
        # 键是（吧名或 None，tt）。
        self.search_rows: dict[tuple[str | None, str], list[dict[str, Any]]] = {}
        self.exact_forum: dict[str, Any] | list[Any] = []
        self.similar_forums: list[dict[str, Any]] = []
        self.requests: list[httpx2.Request] = []
        # 接下来几次请求先按这里的来：异常就抛出，响应就直接返回，None 表示正常处理。
        self.script: list[httpx2.Response | Exception | None] = []
        # 有的老帖子不理会热门排序，照样按楼层给，也带楼号。
        self.ignores_hot = False
        self.transport = httpx2.MockTransport(self.handle)
        self._routes = {
            ("GET", "tieba.baidu.com", "/mo/q/search/thread"): self._search,
            ("GET", "tieba.baidu.com", "/mo/q/search/forum"): self._search_forums,
            ("POST", "c.tieba.baidu.com", "/c/f/frs/page"): self._forum_page,
            ("POST", "tieba.baidu.com", "/c/f/pb/page"): self._thread_page,
            ("POST", "tieba.baidu.com", "/c/f/pb/floor"): self._reply_page,
        }

    def add(self, *items: FakeThread | FakeForum) -> None:
        for item in items:
            if isinstance(item, FakeThread):
                self.threads[item.id] = item
            else:
                self.forums[item.name] = item

    @property
    def paths(self) -> list[str]:
        return [request.url.path.rsplit("/", 1)[-1] for request in self.requests]

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.script:
            step = self.script.pop(0)
            if isinstance(step, Exception):
                raise step
            if step is not None:
                return step
        route = self._routes.get((request.method, request.url.host, request.url.path))
        return route(request) if route else httpx2.Response(404)

    # ---- JSON 接口 ----

    def _search(self, request: httpx2.Request) -> httpx2.Response:
        query = request.url.params
        rows = self.search_rows.get((query.get("fname"), query["tt"]), [])
        size = int(query.get("rn", 20))
        page = int(query["pn"])
        shown = rows[(page - 1) * size : page * size]
        has_more = page * size < len(rows)
        if not shown:
            # 越界时不报错，把第 1 页再给一遍。
            shown, has_more = rows[:size], False
        return _json({"no": 0, "error": "success", "data": {"has_more": int(has_more), "post_list": shown or None}})

    def _search_forums(self, request: httpx2.Request) -> httpx2.Response:
        data = {"exactMatch": self.exact_forum, "fuzzyMatch": self.similar_forums, "has_more": 0}
        return _json({"no": 0, "error": "success", "data": data})

    def _forum_page(self, request: httpx2.Request) -> httpx2.Response:
        form = dict(parse_qsl(request.content.decode("ascii"), keep_blank_values=True, strict_parsing=True))
        sign = form.pop("sign")
        raw = "".join(sorted(f"{key}={value}" for key, value in form.items())) + "tiebaclient!!!"
        if sign != hashlib.md5(raw.encode()).hexdigest().upper():
            return _json({"error_code": 110001, "error_msg": "未知错误"})
        asked = form["kw"]
        forum = self.forums.get(asked) or self.forums.get(asked.removesuffix("吧"))
        if forum is None:
            return _json({"error_code": 3, "error_msg": "该吧还未建立，去看看其他贴吧吧"})
        page = int(form["pn"])
        if form["sort_type"] == "-1":
            rows, has_more = _slice(forum.featured, page, THREADS_PER_PAGE)
        else:
            rows, has_more = _slice(forum.threads, page, THREADS_PER_PAGE)
            if not rows and page > 1:
                # 翻过头就退回第 1 页，还说有下一页。
                rows, has_more = forum.threads[:THREADS_PER_PAGE], True
        return _json(
            {
                "error_code": 0,
                "error_msg": "",
                "forum": {
                    "id": forum.id,
                    "name": forum.name,
                    "member_num": 123_456,
                    "thread_num": len(forum.threads),
                    "post_num": 7_890_000,
                    "slogan": "编出来的标语",
                },
                "page": {"has_more": int(has_more), "current_page": page, "total_page": 0},
                "thread_list": rows,
                "user_list": [{"id": _user_ids["列表作者"], "name": "raw_name", "name_show": "列表作者"}],
            }
        )

    # ---- protobuf 接口 ----

    def _thread_page(self, request: httpx2.Request) -> httpx2.Response:
        asked = _decode(request, PbPageRequest()).data
        hot = asked.r == 2 and not self.ignores_hot
        response = PbPageResponse()
        thread = self.threads.get(asked.kz)
        if thread is None:
            return _error(response, 350008, "该贴已被删除，请浏览其他贴子")
        posts = [post for post in thread.posts if not asked.lz or post.author == thread.op]
        data = response.data
        if asked.pid:
            index = next((n for n, post in enumerate(posts) if post.id == asked.pid), None)
            if index is None and asked.lz and asked.pid in thread.ids:
                # 只看楼主时，定位到别人的楼层会错位到更早的一层楼主。
                index = max(n for n, post in enumerate(posts) if post.id < asked.pid)
            if index is None:
                return _error(response, 1989002, "加载数据失败")
            shown = posts[index : index + 17]
            data.page.current_page = index // FLOORS_PER_PAGE + 1
            data.page.total_page = _pages(posts, FLOORS_PER_PAGE)
            data.page.has_more = int(index + 17 < len(posts))
            data.first_floor_post.CopyFrom(_post(thread.posts[0]))
        elif hot:
            ranked = [posts[0], *sorted(posts[1:], key=lambda post: -post.likes)]
            shown, has_more = _slice(ranked, asked.pn, FLOORS_PER_PAGE)
            data.page.current_page = asked.pn
            data.page.total_page = _pages(posts, FLOORS_PER_PAGE) if shown else 0
            data.page.has_more = int(has_more)
        else:
            total = _pages(posts, FLOORS_PER_PAGE)
            shown, has_more = _slice(posts, min(asked.pn, total), FLOORS_PER_PAGE)
            # 越界时内容是最后一页，页码却照抄请求。
            data.page.current_page = asked.pn
            data.page.total_page = total
            data.page.has_more = int(has_more)
        data.forum.id = 1
        data.forum.name = thread.forum
        _fill_thread(data.thread, thread)
        if shown:
            # 名叫 createTime，其实是这一页第一层的时间。
            data.thread.createTime = START + shown[0].floor * 60
        for post in shown:
            proto = _post(post)
            if hot and post.floor != 1:
                proto.floor = 0
            data.post_list.append(proto)
        for name in {post.author for post in shown}:
            data.user_list.add(id=_user_ids[name], name="raw_name", nameShow=name)
        return _protobuf(response)

    def _reply_page(self, request: httpx2.Request) -> httpx2.Response:
        asked = _decode(request, PbFloorRequest()).data
        response = PbFloorResponse()
        thread = self.threads.get(asked.kz)
        post = next((post for post in thread.posts if post.id == asked.pid), None) if thread else None
        if post is None:
            return _error(response, 29, "floor not exist")
        data = response.data
        shown, _ = _slice(post.replies, asked.pn, REPLIES_PER_PAGE)
        data.page.total_count = len(post.replies) + post.deleted_replies
        data.page.total_page = _pages(post.replies, REPLIES_PER_PAGE)
        data.page.current_page = asked.pn
        # has_more 永远是 0，不能信。
        data.forum.name = thread.forum
        data.post.CopyFrom(_post(post, previews=0))
        data.post.author.id = _user_ids[post.author]
        data.post.author.nameShow = post.author
        _fill_thread(data.thread, thread)
        first = (asked.pn - 1) * REPLIES_PER_PAGE + 1
        for number, (author, content) in enumerate(shown, first):
            _add_reply(data.subpost_list, post, number, author, content)
        return _protobuf(response)


def _json(data: Any) -> httpx2.Response:
    return httpx2.Response(200, content=json.dumps(data).encode())


def _protobuf(message: Message) -> httpx2.Response:
    return httpx2.Response(200, content=message.SerializeToString())


def _error(response: Any, code: int, message: str) -> httpx2.Response:
    response.error.error_code = code
    response.error.error_msg = message
    return _protobuf(response)


def _decode(request: httpx2.Request, message: Any) -> Any:
    """拆开只有一个部分的 multipart。"""
    boundary = request.headers["content-type"].partition("boundary=")[2].encode()
    head, _, rest = request.content.partition(b"\r\n\r\n")
    assert head.startswith(b"--" + boundary) and b'name="data"; filename="file"' in head
    body, _, tail = rest.rpartition(b"\r\n--" + boundary)
    assert tail == b"--\r\n"
    message.ParseFromString(body)
    return message


def _slice(items: list[Any], page: int, size: int) -> tuple[list[Any], bool]:
    return items[(page - 1) * size : page * size], page * size < len(items)


def _pages(items: list[Any], size: int) -> int:
    return max((len(items) + size - 1) // size, 1)


def _fill_thread(proto: Any, thread: FakeThread) -> None:
    proto.id = thread.id
    proto.title = thread.title
    proto.replyNum = len(thread.posts) - 1
    # 真实返回里 authorId 是 0，楼主只在 author 里。
    proto.author.id = _user_ids[thread.op]
    proto.author.name = "raw_name"
    proto.author.nameShow = thread.op


def _post(post: FakePost, *, previews: int = 4) -> ProtoPost:
    proto = ProtoPost(id=post.id, floor=post.floor, time=START + post.floor * 60, author_id=_user_ids[post.author])
    proto.content.extend(post.contents if post.contents is not None else [text(post.text)])
    proto.agree.agreeNum = post.likes
    proto.is_fold = int(post.folded)
    proto.sub_post_number = len(post.replies) + post.deleted_replies
    for number, (author, content) in enumerate(post.replies[:previews], 1):
        _add_reply(proto.sub_post_list.sub_post_list, post, number, author, content)
    return proto


def _add_reply(target: Any, post: FakePost, number: int, author: str, content: str) -> None:
    reply = target.add(id=post.id * 100 + number, time=START + post.floor * 60 + number, author_id=_user_ids[author])
    reply.author.id = _user_ids[author]
    reply.author.nameShow = author
    reply.content.append(text(content))


def demo() -> FakeTieba:
    """一个小小的假贴吧，五个工具都有东西可查。"""
    tieba = FakeTieba()
    thread = make_thread(replies={2: 3, 4: 37})
    tieba.add(thread, FakeForum(1, "示例", threads=many_rows(45), featured=many_rows(3, first=9_100)))
    tieba.search_rows = {
        (None, "2"): [search_row(thread.id)],
        ("示例", "1"): [search_row(thread.id)],
        ("示例", "3"): [reply_row(thread.id, thread.ids[3])],
    }
    tieba.exact_forum = forum_row("示例", slogan="编出来的标语", intro="编出来的简介")
    tieba.similar_forums = [forum_row("示例二"), forum_row("示例三", members=0)]
    return tieba


def many_rows(total: int, *, first: int = 9_000, pinned: int = 0) -> list[dict[str, Any]]:
    return [thread_row(first + n, f"列表帖子 {n}", is_top=int(n < pinned)) for n in range(total)]
