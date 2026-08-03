from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import redis


@dataclass(slots=True)
class CacheValue:
    value: Any
    expires_at: float | None = None


class InMemoryCache:
    def __init__(self) -> None:
        self._store: dict[str, CacheValue] = {}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.expires_at is not None and entry.expires_at <= __import__("time").time():
            self._store.pop(key, None)
            return None
        return entry.value

    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        expires_at = None if ttl_seconds is None else __import__("time").time() + ttl_seconds
        self._store[key] = CacheValue(value=value, expires_at=expires_at)

    def delete(self, key: str) -> None:
        self._store.pop(key, None)


class RedisCache:
    def __init__(self, redis_url: str) -> None:
        self._client = redis.Redis.from_url(redis_url, decode_responses=True)

    def get(self, key: str) -> Any | None:
        payload = self._client.get(key)
        if payload is None:
            return None
        return json.loads(payload)

    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        payload = json.dumps(value)
        if ttl_seconds is None:
            self._client.set(key, payload)
        else:
            self._client.setex(key, ttl_seconds, payload)

    def delete(self, key: str) -> None:
        self._client.delete(key)


class CacheService:
    def __init__(self, storage: InMemoryCache | RedisCache | None = None) -> None:
        self._storage = storage or InMemoryCache()

    def get(self, key: str) -> Any | None:
        return self._storage.get(key)

    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        self._storage.set(key, value, ttl_seconds)

    def delete(self, key: str) -> None:
        self._storage.delete(key)


def build_cache_service(redis_url: str | None = None) -> CacheService:
    if redis_url:
        return CacheService(storage=RedisCache(redis_url))
    return CacheService(storage=InMemoryCache())
