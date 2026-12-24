from __future__ import annotations

from collections.abc import Callable

import anyio
import httpx2
import pytest
from helpers import Clock

from tieba_search.errors import BadResponse, Blocked, NetworkFailure
from tieba_search.transport import COOL_DOWN_SECONDS, RateLimiter, Transport, make_http_client

pytestmark = pytest.mark.anyio

URL = "https://tieba.baidu.com/mo/q/search/thread"
Step = httpx2.Response | Exception


class Script:
    """按顺序给出响应或者抛出异常，并记下收到的请求。"""

    def __init__(self, *steps: Step) -> None:
        self.steps = list(steps)
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def make(clock: Clock, handler: Callable[..., object], **options: object) -> Transport:
    limiter = RateLimiter(clock=clock, sleep=clock.sleep)
    http = make_http_client(httpx2.MockTransport(handler))
    return Transport(http, limiter=limiter, clock=clock, sleep=clock.sleep, **options)


async def fetch(transport: Transport, **params: str) -> bytes:
    return await transport.get(URL, params=params, headers={"User-Agent": "test"})


def redirect(location: str, status: int = 302) -> httpx2.Response:
    return httpx2.Response(status, headers={"location": location})


async def test_encodes_parameters(clock: Clock) -> None:
    script = Script(httpx2.Response(200, content=b"{}"))
    assert await fetch(make(clock, script), word="a+b 显卡&x=1") == b"{}"
    assert script.requests[0].url.query == b"word=a%2Bb+%E6%98%BE%E5%8D%A1%26x%3D1"
    assert script.requests[0].headers["user-agent"] == "test"


@pytest.mark.parametrize("url", ["https://example.com/", "http://tieba.baidu.com/", "https://tiebac.baidu.com/"])
async def test_only_talks_to_tieba(clock: Clock, url: str) -> None:
    script = Script()
    transport = make(clock, script)
    with pytest.raises(ValueError, match="不允许"):
        await transport.get(url, params={}, headers={})
    with pytest.raises(ValueError, match="不允许"):
        await transport.post(url, content=b"", headers={})
    assert script.requests == []


async def test_never_keeps_cookies(clock: Clock) -> None:
    cookie = {"set-cookie": "BAIDUID=abc; Path=/; Domain=.baidu.com"}
    script = Script(httpx2.Response(200, headers=cookie), httpx2.Response(200))
    transport = make(clock, script)
    await fetch(transport)
    await fetch(transport)
    assert "cookie" not in script.requests[1].headers


@pytest.mark.parametrize("proxy", ["http://127.0.0.1:7890", "socks5://127.0.0.1:7890", "socks5h://127.0.0.1:7890"])
async def test_starts_with_common_proxy_settings(monkeypatch: pytest.MonkeyPatch, proxy: str) -> None:
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, proxy)
    monkeypatch.setenv("NO_PROXY", "localhost,127.0.0.1,::1,10.0.0.0/8,*.local")
    async with make_http_client():
        pass


# ---- 重试 ----


@pytest.mark.parametrize(
    "failure",
    [httpx2.ConnectError("x"), httpx2.ReadTimeout("x"), httpx2.RemoteProtocolError("x"), httpx2.Response(502)],
)
async def test_retries_then_succeeds(clock: Clock, failure: Step) -> None:
    script = Script(failure, failure, httpx2.Response(200, content=b"ok"))
    assert await fetch(make(clock, script)) == b"ok"
    assert clock.naps == [0.5, 1.5]


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx2.ConnectError("x"), "连不上贴吧"),
        (httpx2.ProxyError("x"), "连不上贴吧"),
        (httpx2.ConnectTimeout("x"), "超时"),
        (httpx2.Response(503), "HTTP 503"),
    ],
)
async def test_gives_up_after_two_retries(clock: Clock, failure: Step, reason: str) -> None:
    script = Script(failure, failure, failure, httpx2.Response(200))
    with pytest.raises(NetworkFailure, match=reason) as caught:
        await fetch(make(clock, script))
    assert "代理" in str(caught.value)
    assert len(script.requests) == 3


@pytest.mark.parametrize("status", [400, 404, 418])
async def test_other_errors_are_not_retried(clock: Clock, status: int) -> None:
    script = Script(httpx2.Response(status))
    with pytest.raises(BadResponse, match=str(status)):
        await fetch(make(clock, script))
    assert len(script.requests) == 1


# ---- 风控 ----


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(403),
        httpx2.Response(429),
        redirect("https://wappass.baidu.com/static/captcha/tuxing.html?ak=1"),
        redirect("https://passport.baidu.com/v2/?login"),
        redirect("https://tieba.baidu.com/verify?type=captcha"),
        httpx2.Response(200, content="<!DOCTYPE html><title>百度安全验证</title>".encode()),
        httpx2.Response(200, content=b"  <html><script src='https://wappass.baidu.com/x.js'></script></html>"),
    ],
    ids=["403", "429", "captcha", "login", "captcha-path", "html-title", "html-script"],
)
async def test_stops_when_blocked(clock: Clock, response: httpx2.Response) -> None:
    script = Script(response)
    with pytest.raises(Blocked, match="先停下来"):
        await fetch(make(clock, script))
    assert len(script.requests) == 1


async def test_cool_down_keeps_requests_away(clock: Clock) -> None:
    script = Script(httpx2.Response(200), httpx2.Response(200))
    transport = make(clock, script)
    transport.cool_down()
    with pytest.raises(Blocked, match="5 分钟后"):
        await fetch(transport)
    # 冷却期间再试，不会把时间往后推。
    clock.now += COOL_DOWN_SECONDS - 30
    with pytest.raises(Blocked, match="1 分钟后"):
        await fetch(transport)
    transport.cool_down()
    assert script.requests == []
    clock.now += 30
    await fetch(transport)
    assert len(script.requests) == 1


# ---- 重定向 ----


async def test_follows_redirects_inside_baidu(clock: Clock) -> None:
    script = Script(redirect("/other?a=1"), redirect("https://a.baidu.com/x"), httpx2.Response(200, content=b"ok"))
    assert await fetch(make(clock, script)) == b"ok"
    assert [str(request.url) for request in script.requests[1:]] == [
        "https://tieba.baidu.com/other?a=1",
        "https://a.baidu.com/x",
    ]


@pytest.mark.parametrize(
    "location",
    [
        "https://example.com/",
        "https://baidu.com.example.com/",
        "https://notbaidu.com/",
        "http://tieba.baidu.com/x",
        "file:///etc/passwd",
        "//127.0.0.1/x",
    ],
)
async def test_refuses_other_redirects(clock: Clock, location: str) -> None:
    script = Script(redirect(location))
    with pytest.raises(BadResponse, match="重定向"):
        await fetch(make(clock, script))
    assert len(script.requests) == 1


async def test_redirects_are_limited(clock: Clock) -> None:
    script = Script(*[redirect(f"/{n}") for n in range(10)])
    with pytest.raises(BadResponse, match="一直在重定向"):
        await fetch(make(clock, script))
    assert len(script.requests) == 4


async def test_post_is_never_redirected(clock: Clock) -> None:
    script = Script(redirect("https://tieba.baidu.com/x", 307))
    with pytest.raises(BadResponse, match="重定向"):
        await make(clock, script).post(URL, content=b"data", headers={})
    assert len(script.requests) == 1


# ---- 响应 ----


async def test_response_size_is_limited(clock: Clock) -> None:
    script = Script(httpx2.Response(200, content=b"x" * 11), httpx2.Response(200, content=b"x" * 10))
    transport = make(clock, script, max_response_bytes=10)
    with pytest.raises(BadResponse, match="超过"):
        await fetch(transport)
    assert await fetch(transport) == b"x" * 10


async def test_web_page_is_not_data(clock: Clock) -> None:
    script = Script(httpx2.Response(200, content=b"<html><body>hello</body></html>"))
    with pytest.raises(BadResponse, match="网页"):
        await fetch(make(clock, script))


# ---- 限速 ----


async def test_rate_limit_allows_a_small_burst(clock: Clock) -> None:
    limiter = RateLimiter(rate=1, burst=3, clock=clock, sleep=clock.sleep)
    sent = []
    for _ in range(6):
        await limiter.wait()
        sent.append(clock.now - 1_000)
    assert sent == [0, 0, 0, 1, 2, 3]
    # 歇够了，又能连发三次。
    clock.now += 60
    start = clock.now
    for _ in range(4):
        await limiter.wait()
    assert clock.now - start == 1


async def test_waiting_requests_queue_up() -> None:
    """同时来的请求依次往后排，不会一起放行。"""
    naps = []

    async def sleep(seconds: float) -> None:
        naps.append(seconds)

    limiter = RateLimiter(rate=1, burst=1, clock=lambda: 0.0, sleep=sleep)
    async with anyio.create_task_group() as group:
        for _ in range(4):
            group.start_soon(limiter.wait)
    assert naps == [1, 2, 3]


async def test_at_most_two_requests_at_once(clock: Clock) -> None:
    active = peak = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await anyio.sleep(0.01)
        active -= 1
        return httpx2.Response(200)

    transport = make(clock, handler)
    async with anyio.create_task_group() as group:
        for _ in range(8):
            group.start_soon(fetch, transport)
    assert peak == 2
