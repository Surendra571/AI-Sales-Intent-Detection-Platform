from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.api.dependencies import AuthContext, get_auth_context, get_pagination
from app.db.session import SessionLocal
from app.models.captured_signal import CapturedSignal

router = APIRouter(prefix="/api/v1", tags=["signals"])


@router.get("/signals")
def list_signals(
    brand_id: str | None = Query(default=None),
    signal_type: str | None = Query(default=None),
    source_type: str | None = Query(default=None),
    pagination: dict[str, int] = Depends(get_pagination),
    auth: AuthContext = Depends(get_auth_context),
) -> dict[str, Any]:
    del auth
    with SessionLocal() as session:
        stmt = select(CapturedSignal)
        count_stmt = select(func.count(CapturedSignal.id))
        if brand_id:
            stmt = stmt.where(CapturedSignal.brand_id == brand_id)
            count_stmt = count_stmt.where(CapturedSignal.brand_id == brand_id)
        if signal_type:
            stmt = stmt.where(CapturedSignal.signal_type.ilike(f"%{signal_type}%"))
            count_stmt = count_stmt.where(CapturedSignal.signal_type.ilike(f"%{signal_type}%"))
        if source_type:
            stmt = stmt.where(CapturedSignal.source_url.ilike(f"%{source_type}%"))
            count_stmt = count_stmt.where(CapturedSignal.source_url.ilike(f"%{source_type}%"))

        items = session.scalars(stmt.order_by(CapturedSignal.created_at.desc()).offset(pagination["offset"]).limit(pagination["limit"])).all()
        total = session.scalar(count_stmt) or 0
        return {
            "success": True,
            "data": [
                {
                    "id": item.id,
                    "brand_id": item.brand_id,
                    "signal_type": item.signal_type,
                    "source_url": item.source_url,
                    "source_title": item.source_title,
                    "source_snippet": item.source_snippet,
                    "evidence": item.evidence,
                    "reason": item.reason,
                    "confidence": item.confidence,
                }
                for item in items
            ],
            "meta": {
                "limit": pagination["limit"],
                "offset": pagination["offset"],
                "count": len(items),
                "total": total,
            },
        }
