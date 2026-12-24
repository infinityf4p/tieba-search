"""报错。文字是写给 AI 看的：出了什么事，要不要重试，换什么办法。"""

from __future__ import annotations


class TiebaError(Exception):
    """能预料到的失败。`str(error)` 会原样交给 AI。"""


class InvalidInput(TiebaError):
    """参数不对，改了再试。"""


class NotFound(TiebaError):
    """吧、帖子或楼层不存在，或者已被删除。"""


class Blocked(TiebaError):
    """403、验证码或风控。停下来，不重试，也不换身份。"""


class NetworkFailure(TiebaError):
    """连不上、超时，或者服务器出错。已经自动重试过。"""


class BadResponse(TiebaError):
    """返回的内容看不懂，多半是接口变了。"""


class ApiFailure(TiebaError):
    """接口返回了错误码。"""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.api_message = message
        detail = f"：{message}" if message else ""
        super().__init__(f"贴吧返回错误 {code}{detail}。可以过一会儿再试一次；还是不行就不用再试了。")
