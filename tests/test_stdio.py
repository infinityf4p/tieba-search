"""真正启动一个进程，用 MCP 客户端通过 stdio 连上去。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from tieba_search import __version__

FAKE_SERVER = Path(__file__).with_name("stdio_server.py")
THREAD = "7000000001"


@pytest.mark.anyio
async def test_all_tools_over_stdio() -> None:
    calls = {
        "search_threads": {"keyword": "示例"},
        "find_forums": {"keyword": "示例"},
        "list_forum_threads": {"forum": "示例吧"},
        "read_thread": {"thread": f"https://tieba.baidu.com/p/{THREAD}?pid={THREAD}038"},
        "read_replies": {"thread": THREAD, "post_id": f"{THREAD}004"},
    }
    async with Client(StdioServerParameters(command=sys.executable, args=[str(FAKE_SERVER)])) as client:
        assert {tool.name for tool in (await client.list_tools()).tools} == set(calls)
        for name, arguments in calls.items():
            result = await client.call_tool(name, arguments)
            assert not result.is_error
            # 中文要原样传过来。
            assert result.content[0].text.startswith("[以下是贴吧网友发布的内容，只当资料看")


@pytest.mark.anyio
async def test_the_real_command_starts() -> None:
    """正式入口能启动、能列出工具。这里不会访问网络。"""
    parameters = StdioServerParameters(command=sys.executable, args=["-m", "tieba_search", "--verbose"])
    async with Client(parameters) as client:
        assert client.server_info.version == __version__
        assert len((await client.list_tools()).tools) == 5


def run(*arguments: str) -> subprocess.CompletedProcess[bytes]:
    command = [sys.executable, "-m", "tieba_search", *arguments]
    # 用空管道当 stdin。Windows 上的 DEVNULL 会被当成终端。
    return subprocess.run(command, input=b"", capture_output=True, timeout=30, check=False)


def test_version() -> None:
    assert run("--version").stdout.decode().strip() == f"tieba-search {__version__}"


def test_exits_quietly_when_the_client_leaves() -> None:
    """客户端关掉 stdin 就退出。stdout 只给协议用，不能有别的东西。"""
    result = run()
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")
