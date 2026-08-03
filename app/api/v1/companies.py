from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from app.api.dependencies import AuthContext, get_auth_context, get_pagination
from app.db.session import SessionLocal
from app.models.brand import Brand

router = APIRouter(prefix="/api/v1", tags=["companies"])


@router.get("/companies")
def list_companies(
    name: str | None = Query(default=None),
    domain: str | None = Query(default=None),
    industry: str | None = Query(default=None),
    country: str | None = Query(default=None),
    pagination: dict[str, int] = Depends(get_pagination),
    auth: AuthContext = Depends(get_auth_context),
) -> dict[str, Any]:
    del auth
    with SessionLocal() as session:
        stmt = select(Brand)
        count_stmt = select(func.count(Brand.id))
        if name:
            stmt = stmt.where(Brand.name.ilike(f"%{name}%"))
            count_stmt = count_stmt.where(Brand.name.ilike(f"%{name}%"))
        if domain:
            stmt = stmt.where(Brand.domain.ilike(f"%{domain}%"))
            count_stmt = count_stmt.where(Brand.domain.ilike(f"%{domain}%"))
        if industry:
            stmt = stmt.where(Brand.industry.ilike(f"%{industry}%"))
            count_stmt = count_stmt.where(Brand.industry.ilike(f"%{industry}%"))
        if country:
            stmt = stmt.where(Brand.country.ilike(f"%{country}%"))
            count_stmt = count_stmt.where(Brand.country.ilike(f"%{country}%"))

        items = session.scalars(stmt.order_by(Brand.created_at.desc()).offset(pagination["offset"]).limit(pagination["limit"])).all()
        total = session.scalar(count_stmt) or 0

        return {
            "success": True,
            "data": [
                {
                    "id": item.id,
                    "name": item.name,
                    "domain": item.domain,
                    "industry": item.industry,
                    "country": item.country,
                    "description": item.description,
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
