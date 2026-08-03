from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(slots=True)
class MetricsSnapshot:
    uptime_seconds: float
    requests: int
    errors: int
    healthy: bool


_REQUEST_COUNT = 0
_ERROR_COUNT = 0
_SERVER_START = time.time()


def increment_request_count() -> None:
    global _REQUEST_COUNT
    _REQUEST_COUNT += 1


def increment_error_count() -> None:
    global _ERROR_COUNT
    _ERROR_COUNT += 1


def metrics_snapshot() -> dict[str, float | int | bool]:
    return {
        "uptime_seconds": round(time.time() - _SERVER_START, 2),
        "requests": _REQUEST_COUNT,
        "errors": _ERROR_COUNT,
        "healthy": True,
    }
