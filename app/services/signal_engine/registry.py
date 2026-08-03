from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.services.signal_engine.enums import SignalCategory
from app.services.signal_engine.models import SignalDefinition


class SignalRegistry:
    def __init__(self) -> None:
        self._definitions: dict[SignalCategory, SignalDefinition] = {}

    def register(self, definition: SignalDefinition) -> None:
        definition.validate()
        self._definitions[definition.category] = definition

    def register_many(self, definitions: list[SignalDefinition]) -> None:
        for definition in definitions:
            self.register(definition)

    def get(self, category: SignalCategory) -> SignalDefinition:
        try:
            return self._definitions[category]
        except KeyError as exc:
            raise KeyError(f"No signal definition registered for {category}") from exc

    def list(self) -> list[SignalDefinition]:
        return sorted(self._definitions.values(), key=lambda item: item.name)

    def register_factory(self, category: SignalCategory, factory: Callable[[], SignalDefinition]) -> None:
        self.register(factory())

    def extend(self, *definitions: SignalDefinition) -> None:
        self.register_many(list(definitions))
