"""read_thread 的过程：找到起点，一页页往后取，放不下时给出续读的办法。

页码一律指「按当前排序的第几页」。`newest` 的第 1 页就是帖子的最后一页。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from . import render
from .client import TiebaClient
from .errors import InvalidInput, TiebaError
from .links import thread_url
from .models import Post, ThreadPage
from .text import format_time, shorten

ThreadSort = Literal["oldest", "newest", "hot"]

# 留给开头的标题信息和结尾的提示。
FRAME_CHARS = 1_000
# 剩余空间比这还少时，就不再为它多取一页。
MIN_ROOM = 800


@dataclass(frozen=True, slots=True)
class ReadRequest:
    thread_id: int
    start_post: int | None = None
    page: int = 1
    page_count: int = 1
    only_op: bool = False
    sort: ThreadSort = "oldest"

    def call(self, *, page: int = 1, page_count: int = 1, start_post: int | None = None) -> str:
        """沿用这次的选项，写出能照抄的下一次调用。默认值不写。"""
        return render.call(
            "read_thread",
            thread=str(self.thread_id) if start_post is None else thread_url(self.thread_id, start_post),
            page=page if page > 1 else None,
            page_count=page_count if page_count > 1 else None,
            only_op=True if self.only_op else None,
            sort=self.sort if self.sort != "oldest" else None,
        )


class ThreadReader:
    """只用一次：`await ThreadReader(...).read()`。"""

    def __init__(self, client: TiebaClient, request: ReadRequest, *, max_chars: int) -> None:
        self._client = client
        self._request = request
        self._room = max(max_chars - FRAME_CHARS, MIN_ROOM)
        self._blocks: list[str] = []
        self._seen: set[int] = set()
        self._notes: list[str] = []
        self._folded = 0
        self._main_post: Post | None = None
        self._shows_main_post = False

    async def read(self) -> str:
        first, page = await self._first_page()
        if _is_past_the_end(first, page):
            return self._no_such_page(first, page)
        posts = self._skip_to_start(self._in_order(page))
        number, last = first, first + self._request.page_count - 1
        while True:
            self._folded += page.folded
            unread = self._add(posts)
            if unread is not None:
                following = self._resume_from(unread, number, pages_left=last - number + 1)
                break
            if number >= page.total_pages:
                following = self._the_end()
                break
            if number == last:
                following = f"下一页：{self._request.call(page=number + 1, page_count=self._request.page_count)}"
                break
            resume = self._request.call(page=number + 1, page_count=last - number)
            if self._room < MIN_ROOM:
                following = f"内容太长，先到这里。下一页：{resume}"
                break
            try:
                upcoming = await self._page(number + 1)
            except TiebaError as error:
                # 前面读到的照样给出去。
                following = f"第 {number + 1} 页没读到：{error}\n要接着读：{resume}"
                break
            if _is_past_the_end(number + 1, upcoming):
                following = self._the_end()
                break
            number, page = number + 1, upcoming
            posts = self._in_order(page)

        body = "\n\n".join(self._blocks) or "（这一页没有能显示的楼层）"
        return "\n".join(self._head(page, first, number)) + f"\n\n{body}\n\n{following}"

    # ---- 取页 ----

    async def _first_page(self) -> tuple[int, ThreadPage]:
        request = self._request
        # 指定了页码就按页码读。热门排序没法按楼层定位，只能在当页里找。
        if request.start_post is None or request.page > 1 or request.sort == "hot":
            return request.page, await self._page(request.page)

        page = self._client.cached_page_with(request.thread_id, request.start_post, only_op=request.only_op)
        if page is None:
            located = await self._client.locate_post(request.thread_id, request.start_post, only_op=request.only_op)
            self._main_post = located.main_post
            if request.only_op and not _has(located, request.start_post):
                raise InvalidInput(
                    f"pid={request.start_post} 这一楼不是楼主发的，只看楼主时没法从它开始读。"
                    "去掉 only_op，或者只传帖子 id。"
                )
            if request.sort == "oldest" and located.page >= located.total_pages:
                # 在最后一页，这一段已经包含后面全部楼层，不用再取整页。
                return located.page, located
            page = await self._server_page(located.page)
            if not _has(page, request.start_post):
                # 页码对不上（比如刚好有楼层被删），至少保证看得到要找的那一楼。
                page = located
        return (page.page if request.sort == "oldest" else page.total_pages - page.page + 1), page

    async def _page(self, number: int) -> ThreadPage:
        if self._request.sort != "newest":
            return await self._server_page(number)
        # 接口的倒序只会把当前页倒过来。要看最新回复，得先知道一共几页，再从最后一页往前取。
        first = await self._server_page(1)
        wanted = first.total_pages - number + 1
        if wanted <= 1:
            return first
        page = await self._server_page(wanted)
        if number == 1 and page.total_pages > page.page:
            # 总页数来自几分钟前的缓存，这期间又多了一页。
            page = await self._server_page(page.total_pages)
        return page

    async def _server_page(self, number: int) -> ThreadPage:
        request = self._request
        page = await self._client.thread_page(
            request.thread_id,
            page=number,
            order="hot" if request.sort == "hot" else "oldest",
            only_op=request.only_op,
        )
        self._main_post = self._main_post or page.main_post
        return page

    # ---- 攒内容 ----

    def _in_order(self, page: ThreadPage) -> Sequence[Post]:
        return page.posts[::-1] if self._request.sort == "newest" else page.posts

    def _skip_to_start(self, posts: Sequence[Post]) -> Sequence[Post]:
        wanted = self._request.start_post
        if wanted is None:
            return posts
        for index, post in enumerate(posts):
            if post.id == wanted:
                return posts[index:]
        self._notes.append(f"（这一页里没有 pid={wanted} 这一楼，下面是整页内容）")
        return posts

    def _add(self, posts: Sequence[Post]) -> Post | None:
        """尽量多放。放不下时返回第一个没显示的楼层，下次从它开始，这样不会漏。"""
        for post in posts:
            if post.id in self._seen:
                continue
            block = render.post(post, self._request.thread_id)
            if len(block) > self._room:
                if self._blocks:
                    return post
                block = render.cut_post(post, self._request.thread_id, self._room)
            self._blocks.append(block)
            self._seen.add(post.id)
            self._room -= len(block) + 2
            self._shows_main_post |= post.floor == 1
        return None

    # ---- 开头和结尾 ----

    def _head(self, page: ThreadPage, first: int, last: int) -> list[str]:
        request, main_post = self._request, self._main_post
        lines = [
            render.NOTICE,
            f"标题：{shorten(page.title, render.TITLE_LIMIT)}",
            render.joined(
                f"吧：{page.forum}" if page.forum else "",
                f"楼主：{page.op}",
                format_time(main_post.created_at) if main_post else "",
                f"回复 {page.replies}",
                "只看楼主" if request.only_op else "",
                self._order_name(page),
                f"第 {first if first == last else f'{first}-{last}'}/{page.total_pages} 页",
            ),
            thread_url(page.thread_id),
        ]
        if main_post and main_post.text and not self._shows_main_post:
            lines.append(f"主楼：{render.excerpt(main_post.text, render.EXCERPT_LIMIT)}")
        lines += self._notes
        if self._folded:
            lines.append(f"（略过 {self._folded} 层被贴吧折叠的）")
        return lines

    def _order_name(self, page: ThreadPage) -> str:
        if self._request.sort == "newest":
            return "最新的在前"
        if self._request.sort == "hot":
            # 热门排序的楼层没有楼号。有楼号就说明接口没理会这个参数，老帖子会这样。
            in_floor_order = any(post.floor > 1 for post in page.posts)
            return "这个帖子没有热门排序，按楼层顺序给出" if in_floor_order else "热门的在前，没有楼号"
        return ""

    def _resume_from(self, post: Post, number: int, *, pages_left: int) -> str:
        # 热门排序没法按楼层定位页码，所以要把页码一起带上。
        page = number if self._request.sort == "hot" else 1
        where = f"从 {post.floor} 楼" if post.floor else "从下一层"
        resume = self._request.call(start_post=post.id, page=page, page_count=pages_left)
        return f"内容太长，先到这里。{where}接着读：{resume}"

    def _the_end(self) -> str:
        return "已经到最早的楼层了。" if self._request.sort == "newest" else "已经到底了。"

    def _no_such_page(self, number: int, page: ThreadPage) -> str:
        if not page.posts:
            return f"没有第 {number} 页，已经超出范围。从头读：{self._request.call()}"
        scope = "只看楼主时" if self._request.only_op else "这个帖子"
        last = self._request.call(page=page.total_pages)
        return f"没有第 {number} 页：{scope}一共 {page.total_pages} 页。最后一页：{last}"


def _has(page: ThreadPage, post_id: int) -> bool:
    return any(post.id == post_id for post in page.posts)


def _is_past_the_end(number: int, page: ThreadPage) -> bool:
    """正序越界时接口照样返回最后一页，热门排序越界时返回空列表。"""
    return number > page.total_pages or (number > 1 and not page.posts)
