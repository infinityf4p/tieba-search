from __future__ import annotations

import time

import pytest

from tieba_search.errors import InvalidInput
from tieba_search.links import ThreadRef, parse_post_id, parse_thread, thread_url


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1234567890", ThreadRef(1234567890)),
        (" 1234567890\n", ThreadRef(1234567890)),
        ("https://tieba.baidu.com/p/1234567890", ThreadRef(1234567890)),
        ("http://tieba.baidu.com/p/1234567890?pn=3#1", ThreadRef(1234567890)),
        ("tieba.baidu.com/p/1234567890/", ThreadRef(1234567890)),
        ("https://c.tieba.baidu.com/p/1234567890", ThreadRef(1234567890)),
        ("HTTPS://TIEBA.BAIDU.COM/p/1234567890", ThreadRef(1234567890)),
        ("https://tieba.baidu.com/p/1234567890?pid=555&cid=0#555", ThreadRef(1234567890, 555)),
        ("https://tieba.baidu.com/p/1234567890?share=9105&post_id=555", ThreadRef(1234567890, 555)),
        ("https://tieba.baidu.com/p/1234567890?pid=abc", ThreadRef(1234567890)),
        ("【示例帖子】https://tieba.baidu.com/p/1234567890?pid=555，点开看看", ThreadRef(1234567890, 555)),
        ("看这个（https://tieba.baidu.com/p/1234567890）", ThreadRef(1234567890)),
        # 前一个不是帖子链接，接着找后面的。
        ("https://tieba.baidu.com/f?kw=x 和 https://tieba.baidu.com/p/42", ThreadRef(42)),
    ],
)
def test_parse_thread(value: str, expected: ThreadRef) -> None:
    assert parse_thread(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "abc",
        "0",
        "-5",
        "12.5",
        "²³",
        "１２３",
        "9" * 25,
        str(2**63),
        "https://tieba.baidu.com/f?kw=示例",
        "https://tieba.baidu.com/p/",
        "https://tieba.baidu.com/p/abc",
        "https://example.com/p/1234567890",
        "https://tieba.baidu.com.example.com/p/1234567890",
        "https://notatieba.example/p/1",
        "https://faketieba.baidu.com/p/1234567890",
    ],
)
def test_parse_thread_rejects(value: str) -> None:
    with pytest.raises(InvalidInput, match="帖子 id"):
        parse_thread(value)


def test_long_text_is_not_slow() -> None:
    started = time.perf_counter()
    with pytest.raises(InvalidInput):
        parse_thread("a" * 200_000)
    assert parse_thread("a" * 200_000 + " https://tieba.baidu.com/p/42") == ThreadRef(42)
    assert time.perf_counter() - started < 1


def test_parse_post_id() -> None:
    assert parse_post_id(" 555 ") == 555
    with pytest.raises(InvalidInput, match="post_id"):
        parse_post_id("3 楼")


def test_links_survive_a_round_trip() -> None:
    assert parse_thread(thread_url(42)) == ThreadRef(42)
    assert parse_thread(thread_url(42, 7)) == ThreadRef(42, 7)
