from __future__ import annotations

from app.services.signal_engine.enums import SignalCategory
from app.services.signal_engine.models import SignalDefinition, SignalEvidence
from app.services.signal_engine.registry import SignalRegistry


class SignalEngineService:
    def __init__(self, registry: SignalRegistry | None = None) -> None:
        self.registry = registry or SignalRegistry()

    def register_default_signals(self) -> None:
        self.registry.extend(
            SignalDefinition(
                category=SignalCategory.HIRING,
                name="Hiring Signal",
                description="Hiring activity indicates growth and scaling intent",
                weight=0.9,
                score_impact=0.2,
            ),
            SignalDefinition(
                category=SignalCategory.COMPLAINT,
                name="Complaint Signal",
                description="Customer complaints suggest operational pressure or dissatisfaction",
                weight=0.8,
                score_impact=0.15,
            ),
            SignalDefinition(
                category=SignalCategory.TECH_STACK,
                name="Tech Stack Signal",
                description="Technology stack changes reflect modernisation and business momentum",
                weight=0.7,
                score_impact=0.1,
            ),
            SignalDefinition(
                category=SignalCategory.FUNDING,
                name="Funding Signal",
                description="Funding events increase expansion and investment confidence",
                weight=1.0,
                score_impact=0.25,
            ),
            SignalDefinition(
                category=SignalCategory.EXPANSION,
                name="Expansion Signal",
                description="Expansion initiatives indicate growth priorities",
                weight=0.85,
                score_impact=0.18,
            ),
            SignalDefinition(
                category=SignalCategory.LEADERSHIP_CHANGE,
                name="Leadership Change Signal",
                description="Leadership transitions can signal strategic change",
                weight=0.75,
                score_impact=0.12,
            ),
            SignalDefinition(
                category=SignalCategory.PRODUCT_LAUNCH,
                name="Product Launch Signal",
                description="Product launches often signal renewed market focus",
                weight=0.8,
                score_impact=0.14,
            ),
            SignalDefinition(
                category=SignalCategory.WAREHOUSE_EXPANSION,
                name="Warehouse Expansion Signal",
                description="Warehouse expansion can reflect rising operational demand",
                weight=0.78,
                score_impact=0.16,
            ),
            SignalDefinition(
                category=SignalCategory.RETURNS_POLICY_CHANGE,
                name="Returns Policy Change Signal",
                description="Returns policy changes can indicate customer experience shifts",
                weight=0.72,
                score_impact=0.11,
            ),
            SignalDefinition(
                category=SignalCategory.SHIPPING_DELAY_MENTION,
                name="Shipping Delay Mention Signal",
                description="Shipping delay mentions suggest fulfilment pressure",
                weight=0.7,
                score_impact=0.13,
            ),
        )

    def score(self, evidence: SignalEvidence) -> float:
        evidence.validate()
        definition = self.registry.get(evidence.category)
        weighted_score = definition.weight * evidence.confidence * definition.score_impact
        return round(weighted_score, 4)

    def describe(self, evidence: SignalEvidence) -> dict[str, object]:
        definition = self.registry.get(evidence.category)
        return {
            "category": evidence.category.value,
            "name": definition.name,
            "description": definition.description,
            "weight": definition.weight,
            "confidence": evidence.confidence,
            "score_impact": definition.score_impact,
            "computed_score": self.score(evidence),
        }

    def get_definition(self, category: SignalCategory) -> SignalDefinition:
        return self.registry.get(category)

    def get_definition_by_name(self, signal_name: str) -> SignalDefinition:
        try:
            category = SignalCategory(signal_name)
        except ValueError as exc:
            raise ValueError(f"Unsupported signal type: {signal_name}") from exc
        return self.registry.get(category)

    def get_supported_categories(self) -> list[SignalCategory]:
        return [item.category for item in self.registry.list()]
