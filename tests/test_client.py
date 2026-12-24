from __future__ import annotations

from typing import Any
from urllib.parse import parse_qsl

import anyio
import httpx2
import pytest
from fake_tieba import FakeForum, FakeTieba, _decode, many_rows, reply_row, search_row
from helpers import Clock

from tieba_search._proto.PbFloorRequest_pb2 import PbFloorRequest
from tieba_search._proto.PbPageRequest_pb2 import PbPageRequest
from tieba_search.client import FORUM_NAME_CACHE_SECONDS, PAGE_CACHE_SECONDS, TiebaClient
from tieba_search.errors import Blocked, NotFound
from tieba_search.transport import COOL_DOWN_SECONDS

pytestmark = pytest.mark.anyio

THREAD = 7_000_000_001


async def read(client: TiebaClient, page: int = 1, **options: Any) -> Any:
    return await client.thread_page(THREAD, page=page, **({"order": "oldest", "only_op": False} | options))


async def search(client: TiebaClient, **options: Any) -> Any:
    defaults = {"forum": None, "sort": "relevance", "target": "threads", "page": 1}
    return await client.search("显卡 a+b", **(defaults | options))


# ---- 发出去的请求 ----


async def test_thread_request(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    await read(client, page=2, order="hot", only_op=True)
    [request] = tieba.requests
    assert str(request.url) == "https://tieba.baidu.com/c/f/pb/page?cmd=302001&format=protobuf"
    assert request.headers["user-agent"] == "tieba/12.52.1.0"
    data = _decode(request, PbPageRequest()).data
    assert (data.kz, data.pn, data.r, data.lz, data.rn, data.floor_rn, data.with_floor) == (THREAD, 2, 2, 1, 15, 4, 1)
    # 公共字段只有这几个，没有任何和登录有关的东西。
    common = {field.name: value for field, value in data.common.ListFields()}
    client_id = common["_client_id"]
    assert common == {
        "_client_type": 2,
        "_client_version": "12.52.1.0",
        "_client_id": client_id,
        "cuid": client_id,
        "cuid_galaxy2": client_id,
        "from": "1020031h",
        "net_type": 1,
        "pversion": "1.0.3",
        "user_agent": "tieba/12.52.1.0",
    }


async def test_replies_request(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    await client.reply_page(THREAD, thread.ids[3], page=2)
    data = _decode(tieba.requests[0], PbFloorRequest()).data
    assert (data.kz, data.pid, data.pn, data.spid) == (THREAD, thread.ids[3], 2, 0)


async def test_forum_request(client: TiebaClient, tieba: FakeTieba) -> None:
    tieba.add(FakeForum(1, "示例"))
    await client.forum_page("示例吧", sort="featured", page=3)
    [request] = tieba.requests
    assert str(request.url) == "https://c.tieba.baidu.com/c/f/frs/page"
    assert request.headers["cookie"] == "ka=open"
    form = dict(parse_qsl(request.content.decode()))
    assert {name: form[name] for name in ("kw", "pn", "sort_type", "is_good", "cid")} == {
        "kw": "示例吧",
        "pn": "3",
        "sort_type": "-1",
        "is_good": "1",
        "cid": "0",
    }
    assert not {"BDUSS", "stoken", "tbs"} & set(form)


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, {"tt": "2", "ct": "1", "cv": "99.9.101", "st": "2", "pn": "1"}),
        ({"sort": "newest", "page": 4}, {"tt": "2", "ct": "1", "cv": "99.9.101", "st": "5", "pn": "4"}),
        (
            {"forum": "示例", "sort": "oldest"},
            {"tt": "1", "ct": "2", "cv": "12.52.1.0", "st": "0", "pn": "1", "fname": "示例", "rn": "30"},
        ),
        (
            {"forum": "示例", "target": "replies"},
            {"tt": "3", "ct": "2", "cv": "12.52.1.0", "st": "2", "pn": "1", "fname": "示例", "rn": "30"},
        ),
    ],
)
async def test_search_request(client: TiebaClient, tieba: FakeTieba, options: Any, expected: dict[str, str]) -> None:
    await search(client, **options)
    [request] = tieba.requests
    assert dict(request.url.params) == {"word": "显卡 a+b"} | expected
    assert request.headers["referer"].isascii()
    assert "cookie" not in request.headers


async def test_client_id_is_random(tieba: FakeTieba, transport: Any, thread: Any) -> None:
    for _ in range(2):
        await read(TiebaClient(transport))
    first, second = (_decode(request, PbPageRequest()).data.common._client_id for request in tieba.requests)
    assert first != second


# ---- 缓存 ----


async def test_pages_are_cached_for_a_few_minutes(
    client: TiebaClient, tieba: FakeTieba, thread: Any, clock: Clock
) -> None:
    first = await read(client)
    clock.now += PAGE_CACHE_SECONDS - 5
    assert await read(client) is first
    assert len(tieba.requests) == 1
    # 排序或者只看楼主不同，就是另一份。
    await read(client, order="hot")
    await read(client, only_op=True)
    assert len(tieba.requests) == 3
    clock.now += 60
    await read(client)
    assert len(tieba.requests) == 4


async def test_page_past_the_end_is_cached_as_the_last_page(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    last = await read(client, page=99)
    assert (last.page, last.total_pages) == (3, 3)
    assert await read(client, page=3) is last
    assert len(tieba.requests) == 1


async def test_identical_requests_are_sent_once(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    tieba.add(FakeForum(1, "示例", threads=many_rows(1)))
    async with anyio.create_task_group() as group:
        for _ in range(5):
            group.start_soon(read, client)
            group.start_soon(client.resolve_forum, "示例")
    assert sorted(tieba.paths) == ["page", "page"]


async def test_failed_requests_are_not_cached(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    tieba.script = [httpx2.Response(404)]
    with pytest.raises(Exception, match="404"):
        await read(client)
    assert (await read(client)).thread_id == THREAD


async def test_find_cached_page_with_a_post(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    page = await read(client, page=2)
    assert client.cached_page_with(THREAD, thread.ids[20], only_op=False) is page
    assert client.cached_page_with(THREAD, thread.ids[20], only_op=True) is None
    assert client.cached_page_with(THREAD, thread.ids[2], only_op=False) is None
    # 热门排序的页不能拿来定位。
    await read(client, order="hot")
    assert client.cached_page_with(THREAD, thread.ids[0], only_op=False) is None


# ---- 吧名 ----


async def test_forum_names_are_resolved_by_tieba(client: TiebaClient, tieba: FakeTieba, clock: Clock) -> None:
    tieba.add(FakeForum(1, "示例"), FakeForum(2, "酒吧"), FakeForum(3, "酒"))
    assert await client.resolve_forum("示例吧") == "示例"
    assert await client.resolve_forum("酒吧") == "酒吧"
    assert await client.resolve_forum("酒") == "酒"
    assert len(tieba.requests) == 3
    # 问过一次就记住，准确的名字也一起记住了。
    await client.resolve_forum("示例吧")
    await client.resolve_forum("示例")
    assert len(tieba.requests) == 3
    clock.now += FORUM_NAME_CACHE_SECONDS
    await client.resolve_forum("示例")
    assert len(tieba.requests) == 4


# ---- 出错 ----


async def test_missing_things_say_what_to_do(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    with pytest.raises(NotFound, match="没有叫「不存在」的吧。用 find_forums"):
        await client.resolve_forum("不存在")
    with pytest.raises(NotFound, match="帖子 5 不存在或者已被删除"):
        await client.thread_page(5, page=1, order="oldest", only_op=False)
    with pytest.raises(NotFound, match="找不到 pid=6 这一楼"):
        await client.locate_post(THREAD, 6, only_op=False)
    with pytest.raises(NotFound, match="找不到 post_id=6 这一楼"):
        await client.reply_page(THREAD, 6, page=1)


async def test_closed_forum(client: TiebaClient, tieba: FakeTieba) -> None:
    tieba.script = [httpx2.Response(200, json={"error_code": 340001, "error_msg": "暂不开放哦"})]
    with pytest.raises(NotFound, match="没有开放，看不了：暂不开放哦"):
        await client.resolve_forum("示例")


@pytest.mark.parametrize(
    "response",
    [httpx2.Response(403), httpx2.Response(200, json={"no": 5, "error": "操作过于频繁"})],
    ids=["http", "message"],
)
async def test_nothing_is_sent_after_a_block(
    client: TiebaClient, tieba: FakeTieba, thread: Any, clock: Clock, response: httpx2.Response
) -> None:
    tieba.script = [response]
    with pytest.raises(Blocked, match="先停下来"):
        await search(client)
    # 换个工具也一样，几分钟内都不再碰贴吧。
    for _ in range(3):
        with pytest.raises(Blocked, match="还在冷却"):
            await read(client)
    assert len(tieba.requests) == 1
    clock.now += COOL_DOWN_SECONDS
    await read(client)
    assert len(tieba.requests) == 2


async def test_queued_requests_stop_after_a_block(client: TiebaClient, tieba: FakeTieba, thread: Any) -> None:
    """并行的几个请求里有一个被拦，还在排队的就不发了。"""
    tieba.script = [httpx2.Response(403)] * 10
    results: list[Exception] = []

    async def attempt(page: int) -> None:
        try:
            await read(client, page=page)
        except Blocked as error:
            results.append(error)

    async with anyio.create_task_group() as group:
        for page in range(1, 9):
            group.start_soon(attempt, page)
    assert len(results) == 8
    assert len(tieba.requests) <= 2


async def test_replies_and_threads_are_searched_separately(client: TiebaClient, tieba: FakeTieba) -> None:
    tieba.search_rows = {("示例", "1"): [search_row(1)], ("示例", "3"): [reply_row(2, 5)]}
    threads = await search(client, forum="示例")
    replies = await search(client, forum="示例", target="replies")
    assert [hit.key for hit in threads.hits] == [(1, 0, 0)]
    assert [hit.key for hit in replies.hits] == [(2, 5, 0)]
