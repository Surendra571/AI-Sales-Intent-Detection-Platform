from __future__ import annotations

import time
from collections import defaultdict


class InMemoryRateLimiter:
    def __init__(self, requests_per_minute: int = 60) -> None:
        self.requests_per_minute = requests_per_minute
        self._window: dict[str, list[float]] = defaultdict(list)

    def allow(self, key: str) -> bool:
        now = time.time()
        bucket = self._window[key]
        bucket[:] = [stamp for stamp in bucket if now - stamp < 60]
        if len(bucket) >= self.requests_per_minute:
            return False
        bucket.append(now)
        return True
