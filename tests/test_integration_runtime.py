from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_runtime_end_to_end_contract() -> None:
    health = client.get("/health")
    ready = client.get("/api/v1/health/ready")
    metrics = client.get("/metrics")

    assert health.status_code == 200
    assert ready.status_code == 200
    assert metrics.status_code == 200
    assert metrics.json()["healthy"] is True
