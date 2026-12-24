from __future__ import annotations

from tieba_search.signing import sign, signed_form


def test_known_signature() -> None:
    assert sign({"b": "2", "a": "1"}) == "42961B9881C2D7CB297E9498F9767789"


def test_signature_uses_the_raw_text() -> None:
    form = signed_form({"kw": "显卡 a+b&c", "a": "1"}).decode("ascii")
    signature = sign({"kw": "显卡 a+b&c", "a": "1"})
    # 签名用原文，提交时才编码，字段按名字排序。
    assert form == f"a=1&kw=%E6%98%BE%E5%8D%A1+a%2Bb%26c&sign={signature}"
