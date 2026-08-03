from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.brand import Brand
from app.repositories.base_repository import BaseRepository


class BrandRepository(BaseRepository[Brand]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Brand)
