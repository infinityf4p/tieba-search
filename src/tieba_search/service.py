"""五个工具各自的逻辑：取数据，处理翻页的坑，排成文字。"""

from __future__ import annotations

from collections.abc import Sequence

from . import render
from .client import ForumSort, SearchSort, SearchTarget, TiebaClient
from .errors import InvalidInput
from .links import parse_post_id, parse_thread, thread_url
from .models import ForumPage, SearchHit
from .reading import FRAME_CHARS, ReadRequest, ThreadReader, ThreadSort
from .render import NOTICE, call, joined
from .text import one_line, shorten

MAX_CHARS = 12_000
FORUMS_SHOWN = 20

_SEARCH_SORT_NAMES = {"relevance": "相关", "newest": "最新的在前", "oldest": "最早的在前"}
_FORUM_SORT_NAMES = {"reply_time": "最后回复时间", "publish_time": "发帖时间", "featured": "只看精华"}


class TiebaSearch:
    def __init__(self, client: TiebaClient, *, max_chars: int = MAX_CHARS) -> None:
        self._client = client
        self._max_chars = max_chars

    # ---- 搜帖 ----

    async def search_threads(
        self,
        keyword: str,
        *,
        forum: str = "",
        sort: SearchSort = "relevance",
        page: int = 1,
        search_in: SearchTarget = "threads",
    ) -> str:
        keyword, asked = _required(keyword, "keyword"), one_line(forum)
        if search_in == "replies" and not asked:
            raise InvalidInput("搜回复必须同时指定 forum，全站只能搜主题帖。加上 forum，或者去掉 search_in。")
        name = await self._client.resolve_forum(asked) if asked else None
        result = await self._client.search(keyword, forum=name, sort=sort, target=search_in, page=page)
        # 页码越界时接口不报错，会把前面的结果再给一遍。和缓存里的前几页比，去掉重复的。
        earlier = (
            self._client.cached_search(keyword, forum=name, sort=sort, target=search_in, page=number)
            for number in range(1, page)
        )
        hits = _new_hits(result.hits, seen={hit.key for shown in earlier if shown for hit in shown.hits})

        head = joined(
            f"搜索：{keyword}",
            f"范围：{_forum_label(name, asked) if name else '全站'}",
            f"排序：{_SEARCH_SORT_NAMES[sort]}",
            "只搜回复" if search_in == "replies" else "",
            f"第 {page} 页",
        )
        if not hits:
            ending = "没有更多结果了。" if page > 1 else f"没有搜到。{_no_hit_advice(name, search_in)}"
            return f"{head}\n{ending}"

        lines = [NOTICE, head, ""]
        lines += [render.search_hit(number, hit) for number, hit in enumerate(hits, 1)]
        lines.append("")
        if len(hits) < len(result.hits):
            lines.append(f"（略过 {len(result.hits) - len(hits)} 条重复的）")
        if result.has_more:
            following = call(
                "search_threads",
                keyword=keyword,
                forum=name,
                sort=sort if sort != "relevance" else None,
                page=page + 1,
                search_in=search_in if search_in != "threads" else None,
            )
            lines.append(f"下一页：{following}")
        else:
            lines.append("没有下一页了。")
        lines.append(_how_to_read(render.thread_argument(hits[0])))
        return "\n".join(lines)

    # ---- 找吧 ----

    async def find_forums(self, keyword: str) -> str:
        keyword = _required(keyword, "keyword")
        result = await self._client.search_forums(keyword)
        forums = [*([result.exact] if result.exact else []), *result.others]
        if not forums:
            return f"没有找到和「{keyword}」有关的吧。换个更短或者更常见的词再试。"
        shown = forums[:FORUMS_SHOWN]
        lines = [NOTICE, f"找吧：{keyword}", ""]
        lines += [
            render.forum_item(number, forum, exact=forum is result.exact) for number, forum in enumerate(shown, 1)
        ]
        lines.append("")
        if result.exact is None:
            lines.append(f"没有正好叫「{keyword}」的吧，上面是相近的。")
        if len(forums) > len(shown):
            lines.append(f"（还有 {len(forums) - len(shown)} 个关系更远的没显示）")
        name = shown[0].name
        lines.append(f"看帖子列表：{call('list_forum_threads', forum=name)}")
        lines.append(f"在吧里搜：{call('search_threads', keyword='关键词', forum=name)}")
        return "\n".join(lines)

    # ---- 吧内列表 ----

    async def list_forum_threads(self, forum: str, *, sort: ForumSort = "reply_time", page: int = 1) -> str:
        asked = _required(forum, "forum")
        result = await self._client.forum_page(asked, sort=sort, page=page)
        name = result.forum.name
        stats = render.forum_stats(result.forum, threads="精华帖" if sort == "featured" else "主题")
        head = [joined(f"吧：{_forum_label(name, asked)}", stats)]
        if result.forum.slogan:
            head.append(f"标语：{shorten(result.forum.slogan, render.TITLE_LIMIT)}")
        head.append(joined(f"排序：{_FORUM_SORT_NAMES[sort]}", f"第 {page} 页"))
        if not result.threads or self._is_past_the_end(result, sort):
            return "\n".join((NOTICE, *head, "没有更多帖子了。" if page > 1 else "这里没有帖子。"))

        lines = [NOTICE, *head, ""]
        lines += [render.thread_item(number, item) for number, item in enumerate(result.threads, 1)]
        lines.append("")
        if result.hidden:
            lines.append(f"（略过 {result.hidden} 条直播、广告或者已删除的）")
        if result.has_more:
            following = call(
                "list_forum_threads", forum=name, sort=sort if sort != "reply_time" else None, page=page + 1
            )
            lines.append(f"下一页：{following}")
        else:
            lines.append("没有下一页了。")
        lines.append(_how_to_read(str(result.threads[0].id)))
        return "\n".join(lines)

    def _is_past_the_end(self, result: ForumPage, sort: ForumSort) -> bool:
        """翻过头时接口不报错，会退回第 1 页的内容。置顶帖只出现在第 1 页，靠它认出来。"""
        if result.page == 1:
            return False
        if any(item.is_top for item in result.threads):
            return True
        first = self._client.cached_forum_page(result.forum.name, sort=sort, page=1)
        if first is None:
            return False
        first_ids = {item.id for item in first.threads}
        repeated = sum(item.id in first_ids for item in result.threads)
        return repeated * 2 > len(result.threads)

    # ---- 读帖 ----

    async def read_thread(
        self,
        thread: str,
        *,
        page: int = 1,
        page_count: int = 1,
        only_op: bool = False,
        sort: ThreadSort = "oldest",
    ) -> str:
        ref = parse_thread(thread)
        request = ReadRequest(ref.thread_id, ref.post_id, page, page_count, only_op, sort)
        return await ThreadReader(self._client, request, max_chars=self._max_chars).read()

    # ---- 楼中楼 ----

    async def read_replies(self, thread: str, post_id: str, *, page: int = 1) -> str:
        thread_id = parse_thread(thread).thread_id
        result = await self._client.reply_page(thread_id, parse_post_id(post_id), page=page)
        post = result.post

        def again(number: int) -> str:
            return call(
                "read_replies",
                thread=str(thread_id),
                post_id=str(post.id),
                page=number if number > 1 else None,
            )

        if page > result.total_pages:
            return (
                f"没有第 {page} 页：这一楼的楼中楼一共 {result.total_pages} 页。最后一页：{again(result.total_pages)}"
            )
        lines = [
            NOTICE,
            f"标题：{shorten(result.title, render.TITLE_LIMIT)}",
            joined(f"吧：{result.forum}" if result.forum else "", thread_url(thread_id, post.id)),
            "",
            render.post_summary(post),
            "",
        ]
        if not result.replies:
            lines.append("这一楼没有楼中楼。" if page == 1 else "这一页没有内容。")
            return "\n".join(lines)
        lines.append(f"楼中楼 {result.total} 条，第 {page}/{result.total_pages} 页：")
        lines += render.reply_lines(result.replies, self._max_chars - FRAME_CHARS)
        lines += ["", f"下一页：{again(page + 1)}" if page < result.total_pages else "已经到底了。"]
        return "\n".join(lines)


def _required(value: str, name: str) -> str:
    text = one_line(value)
    if not text:
        raise InvalidInput(f"{name} 不能为空。")
    return text


def _new_hits(hits: Sequence[SearchHit], seen: set[tuple[int, int, int]]) -> list[SearchHit]:
    fresh: dict[tuple[int, int, int], SearchHit] = {}
    for hit in hits:
        if hit.key not in seen:
            fresh.setdefault(hit.key, hit)
    return list(fresh.values())


def _forum_label(name: str, asked: str) -> str:
    label = name if name.endswith("吧") else f"{name}吧"
    return label if asked in (name, label) else f"{label}（按「{asked}」找到的）"


def _how_to_read(thread: str) -> str:
    return f"读帖：{call('read_thread', thread=thread)}。给人看的网址是 https://tieba.baidu.com/p/帖子id"


def _no_hit_advice(forum: str | None, target: SearchTarget) -> str:
    if forum is None:
        return "换更短、更常见的关键词；或者先用 find_forums 找到相关的吧，再加上 forum 搜。"
    if target == "threads":
        return '换更短的关键词；加上 search_in="replies" 搜回复；或者去掉 forum 全站搜。'
    return "换更短的关键词；或者去掉 search_in，改搜主题帖。"
