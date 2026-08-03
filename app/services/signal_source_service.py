from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.models.signal_source import SignalSource
from app.repositories.signal_source_repository import SignalSourceRepository


class SignalSourceService:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self.session_factory = session_factory

    def _get_repository(self, session: Session) -> SignalSourceRepository:
        return SignalSourceRepository(session)

    def create(self, **kwargs: Any) -> SignalSource:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.create(**kwargs)

    def get_by_id(self, object_id: str) -> SignalSource | None:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.get_by_id(object_id)

    def update(self, object_id: str, **kwargs: Any) -> SignalSource | None:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.update(object_id, **kwargs)

    def delete(self, object_id: str) -> bool:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.delete(object_id)
