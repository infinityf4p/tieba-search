"""清理网友写的文字，以及几种小格式。"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

BEIJING = timezone(timedelta(hours=8))

# 控制字符、零宽字符、改变文字方向的字符、空白占位字符，以及能藏指令的「标签」字符。
# 人看不见，AI 却读得到。保留 U+200D（组合表情要用）和 U+FE0F。
_INVISIBLE = re.compile(
    "[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f"
    "\u200b\u200c\u200e\u200f\u202a-\u202e\u2060-\u206f\u3164\ufeff\uffa0\U000e0000-\U000e01ef]"
)
_SPACES = re.compile(r"[ \t\u00a0]+")
_BLANK_LINES = re.compile(r"\n{3,}")


def clean(text: str) -> str:
    """多行文字：去掉看不见的字符，压缩空格和连续空行。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n").replace("\u2029", "\n")
    text = _SPACES.sub(" ", _INVISIBLE.sub("", text))
    text = "\n".join(line.strip() for line in text.split("\n"))
    return _BLANK_LINES.sub("\n\n", text).strip()


def one_line(text: str) -> str:
    """标题、昵称这类只该占一行的文字。"""
    return " ".join(clean(text).split())


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def indent(text: str, prefix: str = "  ") -> str:
    """网友写的内容一律缩进，顶格的行只由工具来写，这样内容没法冒充工具的话。"""
    return "\n".join(prefix + line if line else "" for line in text.split("\n"))


def format_time(timestamp: int) -> str:
    """秒级时间戳转成北京时间。"""
    if timestamp <= 0:
        return "时间未知"
    return datetime.fromtimestamp(timestamp, BEIJING).strftime("%Y-%m-%d %H:%M")


def format_count(number: int) -> str:
    if number >= 100_000_000:
        return f"{number / 100_000_000:.2f}".rstrip("0").rstrip(".") + " 亿"
    if number >= 10_000:
        return f"{number / 10_000:.1f}".rstrip("0").rstrip(".") + " 万"
    return str(number)
