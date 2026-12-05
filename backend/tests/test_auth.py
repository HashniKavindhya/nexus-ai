from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import User, UserSession
from app.services import auth_service

EMAIL = "alice@example.com"
PASSWORD = "a long test password"
PUBLIC_CSRF = {"X-CSRF-Token": "1"}


@pytest.fixture
def auth_client(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine, tables=[User.__table__, UserSession.__table__])
    database = sessionmaker(engine, expire_on_commit=False)

    def get_test_db():
        with database() as db:
            yield db

    redis = Mock()
    redis.eval.return_value = 1
    monkeypatch.setattr(auth_service, "redis_client", redis)
    app.dependency_overrides[get_db] = get_test_db
    try:
        with TestClient(app, base_url="http://localhost") as client:
            yield client, database, redis
    finally:
        del app.dependency_overrides[get_db]
        engine.dispose()


def authenticate(client):
    credentials = {"email": EMAIL, "password": PASSWORD}
    assert client.post("/api/auth/register", json=credentials, headers=PUBLIC_CSRF).status_code == 201
    return client.post("/api/auth/login", json=credentials, headers=PUBLIC_CSRF)


def test_registration_validation_and_duplicate(auth_client):
    client, database, _ = auth_client
    invalid = client.post(
        "/api/auth/register", json={"email": "invalid", "password": "secret"}, headers=PUBLIC_CSRF
    )
    assert invalid.status_code == 422
    assert "secret" not in invalid.text

    response = authenticate(client)
    assert response.status_code == 200
    with database() as db:
        user = db.scalar(select(User))
        assert user.email == EMAIL
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
        assert auth_service.verify_password(PASSWORD, user.password_hash)
        assert not auth_service.verify_password("wrong", user.password_hash)

    duplicate = client.post(
        "/api/auth/register",
        json={"email": EMAIL.upper(), "password": PASSWORD},
        headers=PUBLIC_CSRF,
    )
    assert duplicate.status_code == 409


def test_login_session_and_revocation(auth_client):
    client, database, _ = auth_client
    response = authenticate(client)
    assert response.status_code == 200
    assert "httponly" in response.headers["set-cookie"].lower()
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/auth/me").json() == response.json()
    schema = client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["NexusSession"]["in"] == "cookie"

    token = client.cookies.get(auth_service.COOKIE_NAME)
    with database() as db:
        assert db.get(UserSession, token) is None
        assert db.get(UserSession, auth_service.digest(token)) is not None

    invalid = client.post(
        "/api/auth/login", json={"email": EMAIL, "password": "wrong"}, headers=PUBLIC_CSRF
    )
    missing = client.post(
        "/api/auth/login",
        json={"email": "missing@example.com", "password": "wrong"},
        headers=PUBLIC_CSRF,
    )
    assert invalid.status_code == missing.status_code == 401
    assert invalid.json() == missing.json()

    assert client.post("/api/auth/logout", headers={"X-CSRF-Token": response.json()["csrf_token"]}).status_code == 204
    client.cookies.set(auth_service.COOKIE_NAME, token)
    assert client.get("/api/auth/me").status_code == 401


def test_expired_session_and_csrf(auth_client):
    client, database, _ = auth_client
    response = authenticate(client)
    assert response.status_code == 200
    assert client.post("/api/auth/logout").status_code == 403
    assert client.post("/api/conversations", json={"title": "Test"}, headers={"X-CSRF-Token": "bad"}).status_code == 403
    with database.begin() as db:
        db.scalar(select(UserSession)).expires_at = datetime.now(UTC) - timedelta(seconds=1)
    assert client.get("/api/auth/me").status_code == 401


def test_public_csrf_gate_and_rate_limit(auth_client):
    client, _, redis = auth_client
    credentials = {"email": EMAIL, "password": PASSWORD}
    assert client.post("/api/auth/register", json=credentials).status_code == 403
    assert client.post("/api/auth/login", json=credentials).status_code == 403
    redis.eval.assert_not_called()
    redis.eval.return_value = 11
    response = client.post("/api/auth/login", json=credentials, headers=PUBLIC_CSRF)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/api/documents", None),
        ("GET", "/api/documents/1/pages", None),
        ("DELETE", "/api/documents/1", None),
        ("POST", "/api/documents/1/index", None),
        ("POST", "/api/search", {"question": "test"}),
        ("POST", "/api/chat", {"question": "test"}),
        ("POST", "/api/agents/research", {"question": "test"}),
        ("GET", "/api/conversations", None),
        ("GET", "/api/conversations/1/messages", None),
        ("GET", "/api/reports/messages/1/pdf", None),
        ("GET", "/api/analytics/overview", None),
    ],
)
def test_research_api_requires_authentication(auth_client, method, path, body):
    client, _, _ = auth_client
    assert client.request(method, path, json=body).status_code == 401
