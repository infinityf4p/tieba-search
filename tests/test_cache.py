from __future__ import annotations

from helpers import Clock

from tieba_search.cache import TTLCache


def test_entries_expire(clock: Clock) -> None:
    cache: TTLCache[str] = TTLCache(ttl=60, max_entries=10, clock=clock)
    cache.set("a", "甲")
    clock.now += 59
    assert cache.get("a") == "甲"
    assert list(cache.items()) == [("a", "甲")]
    # 读一次不会续命。
    clock.now += 1
    assert list(cache.items()) == []
    assert cache.get("a") is None
    assert len(cache) == 0


def test_least_recently_used_goes_first(clock: Clock) -> None:
    cache: TTLCache[int] = TTLCache(ttl=60, max_entries=2, clock=clock)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.get("a")
    cache.set("c", 3)
    assert cache.get("b") is None
    assert [key for key, _ in cache.items()] == ["c", "a"]
