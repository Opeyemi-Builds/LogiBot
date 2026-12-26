"""Tiny TTL cache for hot, read-mostly Supabase lookups."""
import time
from typing import Any, Callable

_store: dict[str, tuple[float, Any]] = {}


def get_or_set(key: str, ttl: float, loader: Callable[[], Any]) -> Any:
    now = time.time()
    hit = _store.get(key)
    if hit and hit[0] > now:
        return hit[1]
    value = loader()
    _store[key] = (now + ttl, value)
    return value


def set(key: str, ttl: float, value: Any) -> None:
    _store[key] = (time.time() + ttl, value)


def invalidate(key: str) -> None:
    _store.pop(key, None)
