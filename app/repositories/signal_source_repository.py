from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.signal_source import SignalSource
from app.repositories.base_repository import BaseRepository


class SignalSourceRepository(BaseRepository[SignalSource]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, SignalSource)
