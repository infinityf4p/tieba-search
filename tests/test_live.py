"""连真贴吧的冒烟测试，默认跳过。总共发十来个请求，带着正常的限速。

    TIEBA_LIVE=1 uv run pytest tests/test_live.py -s

PowerShell 里先执行 $env:TIEBA_LIVE = 1。加 -s 能看到工具返回的内容。
"""

from __future__ import annotations

import os
import re
import sys

import pytest
from helpers import line_with, parse_call
from mcp import Client, StdioServerParameters

pytestmark = [
    pytest.mark.anyio,
    pytest.mark.skipif(os.environ.get("TIEBA_LIVE") != "1", reason="要连真贴吧，设 TIEBA_LIVE=1 才跑"),
]


async def test_five_tools_against_the_real_tieba() -> None:
    """像 AI 那样用：找吧，看列表，读帖，读楼中楼，再搜一次。每一步都用上一步给的提示。"""
    parameters = StdioServerParameters(
        command=sys.executable, args=["-m", "tieba_search", "--verbose"], env=dict(os.environ)
    )
    async with Client(parameters) as client:

        async def call(tool: str, **arguments: object) -> str:
            result = await client.call_tool(tool, arguments)
            text = result.content[0].text
            print(f"\n===== {tool}({arguments})\n{text}")
            assert not result.is_error, text
            return text

        text = await call("find_forums", keyword="显卡")
        name, arguments = parse_call(line_with(text, "看帖子列表："))
        assert (name, arguments) == ("list_forum_threads", {"forum": "显卡"})

        text = await call(name, **arguments)
        assert "吧：显卡吧" in text
        assert "下一页：" in text

        text = await call("list_forum_threads", forum="显卡吧", sort="featured")
        busiest = max(re.findall(r"回复 (\d+) .*thread=(\d+)$", text, re.MULTILINE), key=lambda found: int(found[0]))[1]
        text = await call("read_thread", thread=busiest, page_count=2)
        assert "\n1 楼 " in text
        more = re.findall(r"^（还有 \d+ 条：(read_replies\(.*\))）$", text, re.MULTILINE)
        await call("read_thread", thread=busiest, sort="newest")
        await call("read_thread", thread=busiest, sort="hot")
        assert more, "这个帖子里没有超过 4 条的楼中楼，换一个帖子"
        name, arguments = parse_call(more[0])
        assert "楼中楼 " in await call(name, **arguments)

        text = await call("search_threads", keyword="显卡 推荐")
        assert "范围：全站" in text
        text = await call("search_threads", keyword="风扇", forum="显卡吧", search_in="replies")
        assert "范围：显卡吧" in text
        name, arguments = parse_call(line_with(text, "读帖："))
        wanted = str(arguments["thread"]).partition("pid=")[2]
        text = await call(name, **arguments)
        # 从搜到的那一楼读起。
        assert re.search(r"\[post_id (\d+)\]", text).group(1) == wanted
