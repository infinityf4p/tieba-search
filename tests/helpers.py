"""测试共用的小工具。"""

from __future__ import annotations

import json
import re

_CALL = re.compile(r"(\w+)\((\w+=.*)\)")
_ARGUMENT = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|[^,]+)(?:, |$)')


class Clock:
    """假时钟：睡觉只是把时间往前拨，测试不用真等。"""

    def __init__(self) -> None:
        self.now = 1_000.0
        self.naps: list[float] = []

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.naps.append(seconds)
        self.now += seconds


def parse_call(line: str) -> tuple[str, dict[str, object]]:
    """把提示里能照抄的那句调用拆成工具名和参数。"""
    match = _CALL.search(line)
    assert match, f"这一行里没有调用：{line}"
    arguments = {name: json.loads(value) for name, value in _ARGUMENT.findall(match.group(2))}
    assert arguments, line
    return match.group(1), arguments


def line_with(text: str, start: str) -> str:
    """以 `start` 开头的那一行，必须正好有一行。"""
    lines = [line for line in text.splitlines() if line.startswith(start)]
    assert len(lines) == 1, f"以「{start}」开头的有 {len(lines)} 行：\n{text}"
    return lines[0]


def shown_posts(text: str) -> list[int]:
    """输出里按顺序出现的楼层 id。"""
    return [int(number) for number in re.findall(r"^\S.*\[post_id (\d+)\]$", text, re.MULTILINE)]
