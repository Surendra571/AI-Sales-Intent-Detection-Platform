from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.api.dependencies import AuthContext, get_auth_context, get_pagination
from app.db.session import SessionLocal
from app.models.outreach_sequence import OutreachSequence

router = APIRouter(prefix="/api/v1", tags=["outreach"])


@router.get("/outreach")
def list_outreach(
    brand_id: str | None = Query(default=None),
    sequence_name: str | None = Query(default=None),
    pagination: dict[str, int] = Depends(get_pagination),
    auth: AuthContext = Depends(get_auth_context),
) -> dict[str, Any]:
    del auth
    with SessionLocal() as session:
        stmt = select(OutreachSequence)
        count_stmt = select(func.count(OutreachSequence.id))
        if brand_id:
            stmt = stmt.where(OutreachSequence.brand_id == brand_id)
            count_stmt = count_stmt.where(OutreachSequence.brand_id == brand_id)
        if sequence_name:
            stmt = stmt.where(OutreachSequence.sequence_name.ilike(f"%{sequence_name}%"))
            count_stmt = count_stmt.where(OutreachSequence.sequence_name.ilike(f"%{sequence_name}%"))
        items = session.scalars(stmt.order_by(OutreachSequence.created_at.desc()).offset(pagination["offset"]).limit(pagination["limit"])).all()
        total = session.scalar(count_stmt) or 0
        return {
            "success": True,
            "data": [
                {
                    "id": item.id,
                    "brand_id": item.brand_id,
                    "sequence_name": item.sequence_name,
                    "content": item.content,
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
