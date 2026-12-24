"""经过 MCP 协议调用工具，连的是假贴吧。"""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2
import pytest
from fake_tieba import FakeTieba, demo
from mcp import Client

from tieba_search import __version__
from tieba_search.server import INSTRUCTIONS, create_server

pytestmark = pytest.mark.anyio

THREAD = "7000000001"


@asynccontextmanager
async def connect(tieba: FakeTieba) -> AsyncIterator[Client]:
    async with Client(create_server(tieba.transport)) as client:
        yield client


async def call(tieba: FakeTieba, tool: str, **arguments: Any) -> tuple[bool, str]:
    async with connect(tieba) as client:
        result = await client.call_tool(tool, arguments)
    [content] = result.content
    # 只返回一份文字。再带一份结构化内容的话，会占两倍 token。
    assert result.structured_content is None
    return bool(result.is_error), content.text


async def test_tools_are_read_only_and_described() -> None:
    async with connect(FakeTieba()) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    assert set(tools) == {"search_threads", "find_forums", "list_forum_threads", "read_thread", "read_replies"}
    for tool in tools.values():
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.output_schema is None
        assert tool.description
        properties = tool.input_schema["properties"]
        assert "ctx" not in properties
        # 有的客户端看不懂 anyOf，参数类型都写成最简单的。
        assert all("type" in value and value["description"] for value in properties.values())
    assert {name: tool.input_schema["required"] for name, tool in tools.items()} == {
        "search_threads": ["keyword"],
        "find_forums": ["keyword"],
        "list_forum_threads": ["forum"],
        "read_thread": ["thread"],
        "read_replies": ["thread", "post_id"],
    }
    # 工具说明每次对话都要占 token，别越写越长。
    size = sum(
        len(tool.description) + len(json.dumps(tool.input_schema, ensure_ascii=False)) for tool in tools.values()
    )
    assert size < 2_500


async def test_server_introduces_itself() -> None:
    async with connect(FakeTieba()) as client:
        assert client.instructions == INSTRUCTIONS
        assert (client.server_info.name, client.server_info.version) == ("tieba-search", __version__)


@pytest.mark.parametrize(
    ("tool", "arguments", "expected"),
    [
        ("search_threads", {"keyword": "示例"}, "1. 示例帖子"),
        ("search_threads", {"keyword": "示例", "forum": "示例吧", "search_in": "replies"}, "1. [回复] 示例帖子"),
        ("find_forums", {"keyword": "示例"}, "1. 示例（名字完全一致）"),
        ("list_forum_threads", {"forum": "示例", "sort": "featured"}, "1. 列表帖子 0"),
        ("read_thread", {"thread": THREAD, "sort": "newest", "page_count": 2}, "40 楼 网友40"),
        ("read_replies", {"thread": THREAD, "post_id": f"{THREAD}004"}, "楼中楼 37 条，第 1/2 页："),
        # 有的模型会把 id 写成数字，把数字写成字符串。
        ("read_thread", {"thread": int(THREAD), "page": "2"}, "16 楼 示例楼主"),
        ("read_replies", {"thread": int(THREAD), "post_id": int(f"{THREAD}004")}, "4 楼 网友4"),
    ],
)
async def test_call_each_tool(tool: str, arguments: dict[str, Any], expected: str) -> None:
    is_error, text = await call(demo(), tool, **arguments)
    assert not is_error
    assert text.startswith("[以下是贴吧网友发布的内容")
    assert f"\n{expected}" in text


@pytest.mark.parametrize(
    ("tool", "arguments", "expected"),
    [
        ("read_thread", {"thread": "abc"}, "看不懂 thread='abc'"),
        ("read_thread", {"thread": "5"}, "帖子 5 不存在或者已被删除"),
        ("list_forum_threads", {"forum": "不存在"}, "用 find_forums"),
        ("read_thread", {"thread": THREAD, "page": 0}, "page"),
        ("read_thread", {"thread": THREAD, "page_count": 6}, "page_count"),
        ("read_thread", {"thread": THREAD, "sort": "best"}, "'oldest', 'newest' or 'hot'"),
        ("search_threads", {}, "keyword"),
    ],
)
async def test_errors_tell_the_model_what_is_wrong(tool: str, arguments: dict[str, Any], expected: str) -> None:
    is_error, text = await call(demo(), tool, **arguments)
    assert is_error
    assert expected in text


async def test_unexpected_errors_do_not_leak(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    """没料到的错误：AI 只看到一句笼统的话，详情在日志里。"""
    monkeypatch.setattr("tieba_search.client.parse_search", lambda *_, **__: 1 / 0)
    with caplog.at_level(logging.ERROR):
        is_error, text = await call(demo(), "search_threads", keyword="示例")
    assert is_error
    assert "division" not in text
    assert "ZeroDivisionError" in caplog.text


async def test_blocked_message_reaches_the_model() -> None:
    tieba = demo()
    tieba.script = [httpx2.Response(403)]
    async with connect(tieba) as client:
        first = await client.call_tool("search_threads", {"keyword": "示例"})
        second = await client.call_tool("find_forums", {"keyword": "示例"})
    assert "HTTP 403" in first.content[0].text
    assert "还在冷却，约 5 分钟后" in second.content[0].text
    assert len(tieba.requests) == 1
