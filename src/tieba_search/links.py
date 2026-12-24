"""解析帖子 id 和帖子链接。

参考 TiebaPure-iOS 的 ExternalRoute.swift（GPL-3.0）。只解析帖子，不解析吧名：
吧名末尾的「吧」不能随便去掉，不然「酒吧」会变成「酒」。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

from .errors import InvalidInput

MAX_ID = 2**63 - 1
# 前缀限制长度，免得碰到特别长的文字时越找越慢。
_URL = re.compile(r"(?:https?://)?[a-z0-9.-]{0,30}tieba\.baidu\.com/[^\s<>\"'，。；、）】]*", re.IGNORECASE | re.ASCII)


@dataclass(frozen=True, slots=True)
class ThreadRef:
    thread_id: int
    post_id: int | None = None


def thread_url(thread_id: int, post_id: int | None = None) -> str:
    url = f"https://tieba.baidu.com/p/{thread_id}"
    return url if post_id is None else f"{url}?pid={post_id}"


def parse_thread(value: str) -> ThreadRef:
    """接受纯数字 id、帖子链接，或者夹着链接的分享文字。"""
    text = value.strip()
    thread_id = parse_id(text)
    if thread_id is not None:
        return ThreadRef(thread_id)
    for match in _URL.finditer(text):
        ref = _parse_url(match.group())
        if ref is not None:
            return ref
    raise InvalidInput(
        f"看不懂 thread={value!r}。请传帖子 id（纯数字），或者 https://tieba.baidu.com/p/数字 这样的链接。"
    )


def parse_post_id(value: str) -> int:
    post_id = parse_id(value.strip())
    if post_id is None:
        raise InvalidInput(f"看不懂 post_id={value!r}。请照抄 read_thread 返回的 [post_id 数字]，只要数字。")
    return post_id


def parse_id(text: str) -> int | None:
    # str.isdigit() 会放过「²」这类字符，所以限定 ASCII。
    if not (text.isascii() and text.isdigit()) or len(text) > 19:
        return None
    number = int(text)
    return number if 0 < number <= MAX_ID else None


def _parse_url(url: str) -> ThreadRef | None:
    parts = urlsplit(url if "://" in url else f"https://{url}")
    host = (parts.hostname or "").lower()
    if host != "tieba.baidu.com" and not host.endswith(".tieba.baidu.com"):
        return None
    segments = [segment for segment in parts.path.split("/") if segment]
    if len(segments) < 2 or segments[0] != "p":
        return None
    thread_id = parse_id(segments[1])
    if thread_id is None:
        return None
    query = parse_qs(parts.query)
    for name in ("pid", "post_id"):
        post_id = parse_id(query.get(name, [""])[0])
        if post_id is not None:
            return ThreadRef(thread_id, post_id)
    return ThreadRef(thread_id)
