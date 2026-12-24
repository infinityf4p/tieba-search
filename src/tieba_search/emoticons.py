"""贴吧表情代码转中文名。

表和匹配规则移植自 TiebaPure-iOS 的 TiebaEmoticon.swift（GPL-3.0）。读帖接口自己会带中文名，
这张表只在它没给名字，或者文字里夹着表情代码时才用。
"""

from __future__ import annotations

import re

_NAMES = {
    1: "呵呵", 2: "哈哈", 3: "吐舌", 4: "啊", 5: "酷", 6: "怒", 7: "开心", 8: "汗",
    9: "泪", 10: "黑线", 11: "鄙视", 12: "不高兴", 13: "真棒", 14: "钱", 15: "疑问", 16: "阴险",
    17: "吐", 18: "咦", 19: "委屈", 20: "花心", 21: "呼~", 22: "笑眼", 23: "冷", 24: "太开心",
    25: "滑稽", 26: "勉强", 27: "狂汗", 28: "乖", 29: "睡觉", 30: "惊哭", 31: "生气", 32: "惊讶",
    33: "喷", 34: "爱心", 35: "心碎", 36: "玫瑰", 37: "礼物", 38: "彩虹", 39: "星星月亮", 40: "太阳",
    41: "钱币", 42: "灯泡", 43: "茶杯", 44: "蛋糕", 45: "音乐", 46: "haha", 47: "胜利", 48: "大拇指",
    49: "弱", 50: "OK", 77: "沙发", 78: "手纸", 79: "香蕉", 80: "便便", 81: "药丸", 82: "红领巾",
    83: "蜡烛", 84: "三道杠", 89: "噗",
}  # fmt: skip

_CODE = re.compile(r"image_emoticon(\d{0,3})", re.ASCII)
_TOKEN = re.compile(r"#\(([^()\n]{1,20})\)|\(#([^()\n]{1,20})\)")


def emoticon(code: str, name: str = "") -> str:
    """`code` 形如 image_emoticon25，`name` 是接口给的中文名，可能没有。"""
    name = name.strip()
    if name and not _CODE.fullmatch(name):
        return f"[{name}]"
    match = _CODE.fullmatch(code.strip())
    if match is None:
        return f"[{code.strip()}]" if code.strip() else ""
    return f"[{_NAMES.get(int(match.group(1) or 1), '表情')}]"


def replace_tokens(text: str) -> str:
    """把文字里的 #(滑稽) 换成 [滑稽]。"""
    return _TOKEN.sub(lambda match: emoticon(match.group(1) or match.group(2)), text)
