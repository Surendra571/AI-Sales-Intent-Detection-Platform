from __future__ import annotations

from fastapi import APIRouter

from app.core.monitoring import metrics_snapshot

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def readiness_check() -> dict[str, str | bool]:
    return {"status": "ready", "healthy": True}


@router.get("/health/live")
def liveness_check() -> dict[str, str | bool]:
    return {"status": "alive", "healthy": True}


@router.get("/health/metrics")
def health_metrics() -> dict[str, float | int | bool]:
    return metrics_snapshot()
