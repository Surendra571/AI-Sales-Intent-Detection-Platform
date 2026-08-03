from __future__ import annotations

from app.services.signal_extraction.prompts import JSONExtractionPromptBuilder


def test_openai_mock_contract_returns_expected_payload_shape() -> None:
    builder = JSONExtractionPromptBuilder()
    payload = builder.parse_response(
        '[{"signal_type": "hiring", "confidence": 0.9, "evidence": "We are hiring 8 new engineers.", "snippet": "We are hiring 8 new engineers.", "reason": "Hiring activity indicates expansion."}]'
    )

    assert isinstance(payload, list)
    assert payload[0]["signal_type"] == "hiring"
    assert payload[0]["confidence"] == 0.9
