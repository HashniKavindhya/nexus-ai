from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app
from app.retrieval_eval import relevance_at_k
from app.services import health


def test_liveness_does_not_probe_dependents(monkeypatch):
    connect = Mock(side_effect=AssertionError("No dependency probe expected"))
    monkeypatch.setattr(health.engine, "connect", connect)
    assert TestClient(app, base_url="http://localhost").get("/api/live").json() == {"status": "alive"}
    connect.assert_not_called()


def test_api_rejects_nonlocal_host():
    client = TestClient(app, base_url="http://localhost")
    answer = client.get("/api/live", headers={"Host": "example.test:8082"})
    assert answer.status_code == 400


def test_readiness_distinguishes_dependency_and_llm_status(monkeypatch):
    monkeypatch.setattr(health, "check_redis", lambda: True)
    monkeypatch.setattr(health.circuits, "observed_health", lambda: "unverified")
    client = TestClient(app, base_url="http://localhost")
    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(health.engine, "connect", lambda: connection)
    result = client.get("/api/ready")
    assert result.status_code == 200
    assert result.json()["llm"] == "unverified"
    assert connection.execute.call_count == 3

    connection.execute.side_effect = [None, OperationalError(None, {}, Exception("private DSN"))]
    result = client.get("/api/ready")
    assert result.status_code == 503
    assert result.json()["postgres"] == "connected"
    assert result.json()["schema"] == "unavailable"
    assert "private" not in result.text
    monkeypatch.setattr(health, "check_redis", lambda: False)
    connection.execute.side_effect = OperationalError(None, {}, Exception("private"))
    result = client.get("/api/ready")
    assert result.status_code == 503
    assert result.json()["redis"] == result.json()["postgres"] == "unavailable"


def test_metrics_with_missing_and_short_rankings():
    assert relevance_at_k([9, 2], {1, 2}, 3) == {
        "recall": 0.5, "precision": pytest.approx(1 / 3), "reciprocal_rank": 0.5,
    }
    assert relevance_at_k([], set(), 2) == {"recall": 0, "precision": 0, "reciprocal_rank": 0}
