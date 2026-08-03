from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.api.dependencies import AuthContext, get_auth_context, get_pagination
from app.db.session import SessionLocal
from app.models.research_run import ResearchRun

router = APIRouter(prefix="/api/v1", tags=["runs"])


@router.get("/runs")
def list_runs(
    brand_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    pagination: dict[str, int] = Depends(get_pagination),
    auth: AuthContext = Depends(get_auth_context),
) -> dict[str, Any]:
    del auth
    with SessionLocal() as session:
        stmt = select(ResearchRun)
        count_stmt = select(func.count(ResearchRun.id))
        if brand_id:
            stmt = stmt.where(ResearchRun.brand_id == brand_id)
            count_stmt = count_stmt.where(ResearchRun.brand_id == brand_id)
        if status:
            stmt = stmt.where(ResearchRun.status.ilike(f"%{status}%"))
            count_stmt = count_stmt.where(ResearchRun.status.ilike(f"%{status}%"))
        items = session.scalars(stmt.order_by(ResearchRun.created_at.desc()).offset(pagination["offset"]).limit(pagination["limit"])).all()
        total = session.scalar(count_stmt) or 0
        return {
            "success": True,
            "data": [
                {
                    "id": item.id,
                    "brand_id": item.brand_id,
                    "status": item.status,
                    "summary": item.summary,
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
