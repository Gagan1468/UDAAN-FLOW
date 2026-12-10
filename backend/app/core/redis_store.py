import time
from typing import Any

import redis.asyncio as aioredis

from app.core.config import get_settings


class InMemoryRedis:
    """Thread-safe async in-memory Redis substitute for local unit/integration tests."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, float | None]] = {}

    def _purge_if_expired(self, key: str) -> None:
        entry = self._store.get(key)
        if entry is not None and entry[1] is not None and time.monotonic() > entry[1]:
            del self._store[key]

    async def get(self, key: str) -> str | None:
        self._purge_if_expired(key)
        entry = self._store.get(key)
        return entry[0] if entry else None

    async def set(self, key: str, value: Any, ex: int | None = None) -> bool:
        expires_at = (time.monotonic() + ex) if ex is not None else None
        self._store[key] = (str(value), expires_at)
        return True

    async def incr(self, key: str) -> int:
        self._purge_if_expired(key)
        entry = self._store.get(key)
        current = int(entry[0]) if entry else 0
        new_val = current + 1
        expires_at = entry[1] if entry else None
        self._store[key] = (str(new_val), expires_at)
        return new_val

    async def expire(self, key: str, seconds: int) -> bool:
        self._purge_if_expired(key)
        entry = self._store.get(key)
        if entry is None:
            return False
        self._store[key] = (entry[0], time.monotonic() + seconds)
        return True

    async def delete(self, *keys: str) -> int:
        count = 0
        for key in keys:
            if key in self._store:
                del self._store[key]
                count += 1
        return count

    async def exists(self, key: str) -> int:
        self._purge_if_expired(key)
        return 1 if key in self._store else 0


_redis_client: Any = None


def get_redis() -> Any:
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        if settings.use_in_memory_redis:
            _redis_client = InMemoryRedis()
        else:
            _redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


def set_redis_client(client: Any) -> None:
    global _redis_client
    _redis_client = client
