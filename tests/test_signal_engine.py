from app.services.signal_engine.enums import SignalCategory
from app.services.signal_engine.models import SignalDefinition, SignalEvidence
from app.services.signal_engine.registry import SignalRegistry
from app.services.signal_engine.service import SignalEngineService


def test_engine_registers_default_signals_and_scores() -> None:
    service = SignalEngineService()
    service.register_default_signals()

    assert len(service.get_supported_categories()) == 10

    evidence = SignalEvidence(
        category=SignalCategory.FUNDING,
        name="Funding Signal",
        description="Raised a new funding round",
        confidence=0.92,
        metadata={"source": "press release"},
    )

    result = service.describe(evidence)
    assert result["name"] == "Funding Signal"
    assert result["computed_score"] == 0.23


def test_registry_can_extend_with_new_signal_type() -> None:
    registry = SignalRegistry()
    registry.extend(
        SignalDefinition(
            category=SignalCategory.PRODUCT_LAUNCH,
            name="Launch Event",
            description="A new product launch event",
            weight=0.8,
            score_impact=0.15,
        )
    )

    definition = registry.get(SignalCategory.PRODUCT_LAUNCH)
    assert definition.name == "Launch Event"


def test_validation_rejects_invalid_signal_definition() -> None:
    definition = SignalDefinition(
        category=SignalCategory.HIRING,
        name="",
        description="Invalid configuration",
        weight=1.2,
        score_impact=0.1,
    )

    try:
        definition.validate()
    except ValueError as exc:
        assert "Signal name cannot be empty" in str(exc) or "Signal weight" in str(exc)
    else:
        raise AssertionError("Expected validation to fail")
