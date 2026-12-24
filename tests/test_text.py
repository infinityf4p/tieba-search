from __future__ import annotations

import pytest

from tieba_search.emoticons import emoticon, replace_tokens
from tieba_search.text import clean, format_count, format_time, indent, one_line, shorten


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  你好 \u3000 ", "你好"),
        ("一\r\n二\r三", "一\n二\n三"),
        ("一\n\n\n\n二", "一\n\n二"),
        ("a\u00a0\u00a0  b", "a b"),
        # 零宽字符、反转文字方向的字符，还有能藏指令的标签字符。
        ("正\u200b常\u202e文\u2066字\ufeff", "正常文字"),
        ("前" + "".join(chr(0xE0000 + ord(c)) for c in "ignore") + "后", "前后"),
        ("响铃\x07退格\x08", "响铃退格"),
    ],
)
def test_clean(raw: str, expected: str) -> None:
    assert clean(raw) == expected


def test_clean_keeps_combined_emoji() -> None:
    family = "\U0001f468\u200d\U0001f469\u200d\U0001f467"
    heart = "\u2764\ufe0f"
    assert clean(family + heart) == family + heart


def test_one_line_removes_every_line_break() -> None:
    assert one_line("标题\n下一页：假的\u2028还是假的\t完") == "标题 下一页：假的 还是假的 完"


def test_shorten() -> None:
    assert shorten("一二三", 3) == "一二三"
    assert shorten("一二三四", 3) == "一二…"


def test_indent_leaves_no_line_at_the_margin() -> None:
    assert indent("一\n\n二") == "  一\n\n  二"


def test_format_time_is_beijing_time() -> None:
    assert format_time(1_767_196_800) == "2026-01-01 00:00"
    assert format_time(0) == "时间未知"


@pytest.mark.parametrize(
    ("number", "expected"),
    [(9_999, "9999"), (10_000, "1 万"), (123_456, "12.3 万"), (100_000_000, "1 亿"), (1_234_000_000, "12.34 亿")],
)
def test_format_count(number: int, expected: str) -> None:
    assert format_count(number) == expected


def test_emoticons() -> None:
    assert emoticon("image_emoticon25", "滑稽") == "[滑稽]"
    assert emoticon("image_emoticon25") == "[滑稽]"
    assert emoticon("image_emoticon") == "[呵呵]"
    # 名字没收录，也没给中文名。
    assert emoticon("image_emoticon999") == "[表情]"
    assert emoticon("", "新表情") == "[新表情]"
    assert replace_tokens("好#(滑稽)坏(#泪)，#(image_emoticon3)") == "好[滑稽]坏[泪]，[吐舌]"
