"""网络层：限速、并发上限、重试、响应大小和重定向限制。

所有请求都从这里出去。规矩：

- 只连 tieba.baidu.com 和 c.tieba.baidu.com，重定向只跟到 https 的 *.baidu.com。
- 遇到 403、429、验证码就停，不重试、不换身份，接下来几分钟也不再往外发请求。
- 不保存服务器下发的 Cookie。

大小和重定向限制参考 TiebaPure-iOS 的 TiebaHTTPClient.swift（GPL-3.0）。
"""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Awaitable, Callable, Mapping
from http.cookiejar import CookieJar, DefaultCookiePolicy

import anyio
import httpx2

from .errors import BadResponse, Blocked, NetworkFailure

logger = logging.getLogger(__name__)

ALLOWED_HOSTS = frozenset({"tieba.baidu.com", "c.tieba.baidu.com"})
MAX_RESPONSE_BYTES = 16 * 1024 * 1024
MAX_REDIRECTS = 3
RETRY_DELAYS = (0.5, 1.5)
MAX_CONCURRENT_REQUESTS = 2
COOL_DOWN_SECONDS = 300

BLOCKED_ADVICE = "先停下来，过一段时间再用；不要反复重试，也不要换别的办法绕过。"
# 会把人带去验证或登录的地方。跳到这里就是被拦了。
_CHALLENGE_HOSTS = frozenset({"wappass.baidu.com", "passport.baidu.com", "seccaptcha.baidu.com"})
_CHALLENGE_WORDS = ("captcha", "安全验证", "wappass")

_RETRYABLE = (
    httpx2.TimeoutException,
    httpx2.NetworkError,
    httpx2.ProxyError,
    httpx2.RemoteProtocolError,
)


class RateLimiter:
    """平均每秒 `rate` 次，空闲之后最多连着放行 `burst` 次。"""

    def __init__(
        self,
        *,
        rate: float = 1.0,
        burst: int = 3,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = anyio.sleep,
    ) -> None:
        self._interval = 1.0 / rate
        self._tolerance = self._interval * (burst - 1)
        self._clock = clock
        self._sleep = sleep
        self._next_slot = float("-inf")

    async def wait(self) -> None:
        now = self._clock()
        slot = max(self._next_slot, now)
        # 先占位再睡，这样同时来的请求会依次往后排。
        self._next_slot = slot + self._interval
        delay = slot - self._tolerance - now
        if delay > 0:
            await self._sleep(delay)


def make_http_client(transport: httpx2.AsyncBaseTransport | None = None) -> httpx2.AsyncClient:
    """系统里的代理设置（HTTP_PROXY 等）照常生效。`transport` 只给测试用。"""
    return httpx2.AsyncClient(
        timeout=httpx2.Timeout(10.0, connect=6.0),
        follow_redirects=False,
        cookies=CookieJar(policy=DefaultCookiePolicy(allowed_domains=[])),
        transport=transport,
    )


class Transport:
    def __init__(
        self,
        client: httpx2.AsyncClient,
        *,
        limiter: RateLimiter | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = anyio.sleep,
        max_response_bytes: int = MAX_RESPONSE_BYTES,
    ) -> None:
        self._client = client
        self._limiter = limiter or RateLimiter()
        self._clock = clock
        self._sleep = sleep
        self._max_response_bytes = max_response_bytes
        self._slots = anyio.Semaphore(MAX_CONCURRENT_REQUESTS)
        self._blocked_until = float("-inf")

    async def get(self, url: str, *, params: Mapping[str, str], headers: Mapping[str, str]) -> bytes:
        return await self._send("GET", httpx2.URL(url, params=dict(params)), headers=headers)

    async def post(self, url: str, *, content: bytes, headers: Mapping[str, str]) -> bytes:
        return await self._send("POST", httpx2.URL(url), headers=headers, content=content)

    def cool_down(self) -> None:
        """被拦之后调用：接下来几分钟不再发请求。AI 就算不听劝一直重试，也碰不到贴吧。"""
        if self._clock() >= self._blocked_until:
            self._blocked_until = self._clock() + COOL_DOWN_SECONDS

    def _check_cool_down(self) -> None:
        left = self._blocked_until - self._clock()
        if left > 0:
            raise Blocked(
                f"刚才被贴吧拦下了，还在冷却，约 {math.ceil(left / 60)} 分钟后才会再发请求。"
                "这次没有访问贴吧。先告诉用户，不要接着试。"
            )

    async def _send(
        self, method: str, url: httpx2.URL, *, headers: Mapping[str, str], content: bytes | None = None
    ) -> bytes:
        if url.scheme != "https" or url.host not in ALLOWED_HOSTS:
            raise ValueError(f"不允许请求 {url.host}")
        redirects = 0
        while True:
            status, location, body = await self._attempt(method, url, headers=headers, content=content)
            if location is None:
                return _checked_body(status, body)
            url = _redirect_target(method, url, location)
            redirects += 1
            if redirects > MAX_REDIRECTS:
                raise BadResponse("贴吧一直在重定向，没有返回内容。接口可能变了，先不要再试。")

    async def _attempt(
        self, method: str, url: httpx2.URL, *, headers: Mapping[str, str], content: bytes | None
    ) -> tuple[int, str | None, bytes]:
        """发一次请求。只有连接失败、超时和 5xx 才重试。"""
        for delay in (*RETRY_DELAYS, None):
            try:
                status, location, body = await self._once(method, url, headers=headers, content=content)
            except _RETRYABLE as error:
                reason = _describe(error)
                logger.info("%s %s 失败：%r", method, url.path, error)
                failure: Exception = error
            else:
                if status < 500:
                    return status, location, body
                reason = f"贴吧服务器出错（HTTP {status}）"
                logger.info("%s %s 返回 %s", method, url.path, status)
                failure = NetworkFailure(reason)
            if delay is None:
                raise NetworkFailure(
                    f"{reason}，已经自动重试 {len(RETRY_DELAYS)} 次。过一会儿再试；"
                    "如果电脑设置了代理（HTTP_PROXY / HTTPS_PROXY），检查代理是不是开着。"
                ) from failure
            await self._sleep(delay)
        raise AssertionError("unreachable")

    async def _once(
        self, method: str, url: httpx2.URL, *, headers: Mapping[str, str], content: bytes | None
    ) -> tuple[int, str | None, bytes]:
        async with self._slots:
            await self._limiter.wait()
            # 排队的时候，前一个请求可能刚被拦下。
            self._check_cool_down()
            started = time.monotonic()
            async with self._client.stream(method, url, headers=dict(headers), content=content) as response:
                location = response.headers.get("location") if response.is_redirect else None
                body = b"" if location is not None else await self._read(response)
            logger.debug(
                "%s %s -> %s，%d 字节，%.2f 秒",
                method,
                url.path,
                response.status_code,
                len(body),
                time.monotonic() - started,
            )
            return response.status_code, location, body

    async def _read(self, response: httpx2.Response) -> bytes:
        limit = self._max_response_bytes
        body = bytearray()
        async for chunk in response.aiter_bytes():
            body += chunk
            if len(body) > limit:
                raise BadResponse(f"贴吧返回的内容超过 {limit // (1024 * 1024)} MiB，已经放弃读取。")
        return bytes(body)


def _describe(error: Exception) -> str:
    if isinstance(error, httpx2.TimeoutException):
        return "连接贴吧超时"
    return f"连不上贴吧（{type(error).__name__}）"


def _redirect_target(method: str, current: httpx2.URL, location: str) -> httpx2.URL:
    try:
        target = current.join(location)
    except httpx2.InvalidURL as error:
        raise BadResponse("贴吧返回了看不懂的重定向地址。接口可能变了，先不要再试。") from error
    host = target.host.lower().rstrip(".")
    if host in _CHALLENGE_HOSTS or any(word in str(target).lower() for word in _CHALLENGE_WORDS):
        raise Blocked(f"贴吧要求验证码或登录，这次请求被拦下了。{BLOCKED_ADVICE}")
    trusted = host == "baidu.com" or host.endswith(".baidu.com")
    if method != "GET" or target.scheme != "https" or not trusted:
        raise BadResponse("贴吧把请求重定向到了别处，没有继续跟过去。接口可能变了，先不要再试。")
    return target


def _checked_body(status: int, body: bytes) -> bytes:
    if status == 403:
        raise Blocked(f"贴吧拒绝了这次请求（HTTP 403），多半是触发了风控。{BLOCKED_ADVICE}")
    if status == 429:
        raise Blocked(f"贴吧说请求太频繁（HTTP 429）。{BLOCKED_ADVICE}")
    if not 200 <= status < 300:
        raise BadResponse(f"贴吧返回了意外的状态（HTTP {status}）。接口可能变了，先不要再试。")
    # 正常的返回是 JSON 或 protobuf。返回网页时，多半是验证页。
    head = body[:4096].lstrip().lower()
    if head.startswith((b"<!doctype html", b"<html")):
        text = head.decode("utf-8", "replace")
        if any(word in text for word in _CHALLENGE_WORDS):
            raise Blocked(f"贴吧返回了验证码页面，这次请求被拦下了。{BLOCKED_ADVICE}")
        raise BadResponse("贴吧返回了一个网页，不是数据。接口可能变了，先不要再试。")
    return body
