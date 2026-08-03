from __future__ import annotations

from typing import Generic, TypeVar

from sqlalchemy.orm import Session

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    def __init__(self, session: Session, model_class: type[ModelType]) -> None:
        self.session = session
        self.model_class = model_class

    def get_by_id(self, object_id: str) -> ModelType | None:
        return self.session.get(self.model_class, object_id)

    def create(self, **kwargs: object) -> ModelType:
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        self.session.commit()
        self.session.refresh(instance)
        return instance

    def update(self, object_id: str, **kwargs: object) -> ModelType | None:
        instance = self.get_by_id(object_id)
        if instance is None:
            return None
        for key, value in kwargs.items():
            setattr(instance, key, value)
        self.session.commit()
        self.session.refresh(instance)
        return instance

    def delete(self, object_id: str) -> bool:
        instance = self.get_by_id(object_id)
        if instance is None:
            return False
        self.session.delete(instance)
        self.session.commit()
        return True
