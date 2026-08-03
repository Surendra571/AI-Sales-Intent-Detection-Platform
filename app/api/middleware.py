from __future__ import annotations

import logging
from time import perf_counter

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.monitoring import increment_error_count, increment_request_count
from app.core.rate_limit import InMemoryRateLimiter

logger = logging.getLogger("ai_sales_intent.api")
settings = get_settings()
rate_limiter = InMemoryRateLimiter(requests_per_minute=settings.rate_limit_per_minute)


async def log_request_middleware(request: Request, call_next):
    started = perf_counter()
    client_key = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(client_key):
        return JSONResponse(
            status_code=429,
            content={"success": False, "error": {"code": "rate_limited", "message": "Too many requests"}},
        )
    try:
        response = await call_next(request)
    except Exception as exc:
        increment_error_count()
        increment_request_count()
        duration_ms = round((perf_counter() - started) * 1000, 2)
        logger.exception("request_failed path=%s method=%s duration_ms=%.2f error=%s", request.url.path, request.method, duration_ms, exc)
        return JSONResponse(status_code=500, content={"success": False, "error": {"code": "internal_error", "message": str(exc)}})

    increment_request_count()
    duration_ms = round((perf_counter() - started) * 1000, 2)
    logger.info("request_completed path=%s method=%s duration_ms=%.2f status=%s", request.url.path, request.method, duration_ms, response.status_code)
    return response


async def error_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:
        increment_error_count()
        logger.exception("unhandled_error path=%s method=%s error=%s", request.url.path, request.method, exc)
        return JSONResponse(status_code=500, content={"success": False, "error": {"code": "internal_error", "message": str(exc)}})
