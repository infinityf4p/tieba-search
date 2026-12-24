from __future__ import annotations

import pytest
from fake_tieba import FakeThread, FakeTieba, make_thread
from helpers import Clock

from tieba_search.client import TiebaClient
from tieba_search.service import TiebaSearch
from tieba_search.transport import RateLimiter, Transport, make_http_client


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def tieba() -> FakeTieba:
    return FakeTieba()


@pytest.fixture
def transport(tieba: FakeTieba, clock: Clock) -> Transport:
    limiter = RateLimiter(clock=clock, sleep=clock.sleep)
    return Transport(make_http_client(tieba.transport), limiter=limiter, clock=clock, sleep=clock.sleep)


@pytest.fixture
def client(transport: Transport, clock: Clock) -> TiebaClient:
    return TiebaClient(transport, clock=clock)


@pytest.fixture
def service(client: TiebaClient) -> TiebaSearch:
    return TiebaSearch(client)


@pytest.fixture
def thread(tieba: FakeTieba) -> FakeThread:
    """40 层楼，三页。4 楼有 37 条楼中楼。"""
    thread = make_thread(replies={2: 3, 4: 37})
    tieba.add(thread)
    return thread
