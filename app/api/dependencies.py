from __future__ import annotations

from fastapi import Header, Query
from pydantic import BaseModel


class AuthContext(BaseModel):
    user_id: str = "placeholder-user"
    scopes: list[str] = ["read", "write"]


def get_auth_context(authorization: str | None = Header(default=None, alias="Authorization")) -> AuthContext:
    if authorization and authorization.lower().startswith("bearer "):
        return AuthContext(user_id="placeholder-user", scopes=["read", "write"])
    return AuthContext(user_id="anonymous", scopes=["read"])


def get_pagination(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, int]:
    return {"limit": limit, "offset": offset}
