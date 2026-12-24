"""表单签名和编码。移植自 TiebaPure-iOS 的 TiebaHTTPClient.swift（GPL-3.0）。"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from urllib.parse import quote_plus

FORM_SECRET = "tiebaclient!!!"


def sign(fields: Mapping[str, str], secret: str = FORM_SECRET) -> str:
    """每个字段写成 key=value 原文，排序后直接连起来，加上密钥取 MD5 大写。"""
    raw = "".join(sorted(f"{key}={value}" for key, value in fields.items()))
    return hashlib.md5((raw + secret).encode("utf-8"), usedforsecurity=False).hexdigest().upper()


def signed_form(fields: Mapping[str, str], secret: str = FORM_SECRET) -> bytes:
    """加上 sign，按 key 排序，做 URL 编码。"""
    signed = {**fields, "sign": sign(fields, secret)}
    return "&".join(f"{quote_plus(key)}={quote_plus(signed[key])}" for key in sorted(signed)).encode("ascii")
