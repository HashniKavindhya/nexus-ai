"""Integration coverage for a disposable, migrated PostgreSQL and Redis pair."""

import os
from uuid import uuid4
import json
from unittest.mock import Mock

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agents import planner, researcher, verifier
from app.config import DATABASE_URL
from app.database import SessionLocal
from app.main import app
from app.models import Document, UserSession
from app.schemas import LLMAnswer, ResearchPlan, VerificationResult
from app.services import auth_service, cache_service, indexing_service, rag_service, retrieval_service

pytestmark = pytest.mark.skipif(
    os.getenv("NEXUS_RUN_INTEGRATION") != "1",
    reason="Requires disposable PostgreSQL/pgvector and Redis services",
)


def sign_in(client, name):
    credentials = {"email": f"{name}-{uuid4().hex}@example.com", "password": "integration test password"}
    header = {"X-CSRF-Token": "1"}
    assert client.post("/api/auth/register", json=credentials, headers=header).status_code == 201
    result = client.post("/api/auth/login", json=credentials, headers=header)
    assert result.status_code == 200
    return result.json()["user"]["id"], {"X-CSRF-Token": result.json()["csrf_token"]}


def test_two_account_isolation(monkeypatch, tmp_path):
    from app.services import document_service

    assert DATABASE_URL.database == "nexus_test", "Use a disposable nexus_test database"
    if os.getenv("NEXUS_INTEGRATION_MOCK_REDIS") == "1":
        values = {}
        redis = Mock()
        redis.eval.return_value = 1
        redis.set.side_effect = lambda key, value, **_: values.__setitem__(key, value)
        redis.get.side_effect = values.get
        monkeypatch.setattr(auth_service, "redis_client", redis)
        monkeypatch.setattr(cache_service, "redis_client", redis)

    monkeypatch.setattr(document_service, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(cache_service, "CACHE_ENABLED", True)
    closer = [1.0] + [0.0] * 383
    farther = [0.0, 1.0] + [0.0] * 382
    monkeypatch.setattr(retrieval_service, "generate_query_embedding", lambda _: closer)
    monkeypatch.setattr(indexing_service, "generate_embeddings", lambda texts: [
        farther if "Alice" in text else closer for text in texts
    ])

    def grounded_answer(prompt, **kwargs):
        assert "Alice document" in prompt
        assert "Bob document" not in prompt
        return LLMAnswer(answer="Alice finding [S1]", citations=["S1"], insufficient_evidence=False)

    monkeypatch.setattr(rag_service, "generate_structured_answer", grounded_answer)
    monkeypatch.setattr(researcher, "generate_structured_answer", grounded_answer)
    monkeypatch.setattr(planner, "generate_structured", lambda **_: ResearchPlan(
        objective="Find evidence", tasks=["Find evidence"], requires_analysis=False
    ))
    monkeypatch.setattr(verifier, "generate_structured", lambda **_: VerificationResult(
        approved=True, issues=[], feedback="Approved"
    ))

    def upload(client, headers, title, content):
        response = client.post(
            "/api/documents/upload", headers=headers, data={"title": title},
            files={"file": ("sample.pdf", content, "application/pdf")},
        )
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def pdf(text):
        with pymupdf.open() as file:
            file.new_page().insert_text((72, 72), text)
            return file.tobytes()

    with TestClient(app, base_url="http://localhost", client=("127.0.0.21", 10001)) as alice, TestClient(
        app, base_url="http://localhost", client=("127.0.0.22", 10002)
    ) as bob:
        alice_id, alice_headers = sign_in(alice, "alice")
        bob_id, bob_headers = sign_in(bob, "bob")
        assert bob.post(
            "/api/conversations", headers=alice_headers, json={"title": "Wrong CSRF token"}
        ).status_code == 403
        alice_pdf = pdf("Alice document")
        alice_doc = upload(alice, alice_headers, "Alice document", alice_pdf)
        bob_doc = upload(bob, bob_headers, "Bob document", pdf("Bob document"))
        upload(bob, bob_headers, "Unindexed copy", alice_pdf)
        duplicate = alice.post(
            "/api/documents/upload", headers=alice_headers, data={"title": "Duplicate"},
            files={"file": ("sample.pdf", alice_pdf, "application/pdf")},
        )
        assert duplicate.status_code == 409

        for client, headers, doc in [(alice, alice_headers, alice_doc), (bob, bob_headers, bob_doc)]:
            assert client.post(f"/api/documents/{doc}/index", headers=headers).status_code == 200

        assert [doc["id"] for doc in alice.get("/api/documents").json()] == [alice_doc]
        for method, suffix in [("GET", ""), ("GET", "/pages"), ("POST", "/index"), ("DELETE", "")]:
            assert bob.request(method, f"/api/documents/{alice_doc}{suffix}", headers=bob_headers).status_code == 404

        query = {"question": "What is the evidence?", "top_k": 1}
        search = alice.post("/api/search", headers=alice_headers, json=query)
        assert [hit["document_id"] for hit in search.json()] == [alice_doc]
        assert bob.post("/api/search", headers=bob_headers, json=query).json()[0]["document_id"] == bob_doc
        for endpoint in ("/api/search", "/api/chat", "/api/agents/research"):
            assert bob.post(endpoint, headers=bob_headers, json={**query, "document_id": alice_doc}).status_code == 404

        for endpoint in ("/api/chat", "/api/agents/research"):
            answer = alice.post(endpoint, headers=alice_headers, json=query)
            assert answer.status_code == 200, answer.text
            assert [citation["document_id"] for citation in answer.json()["citations"]] == [alice_doc]

        conversation = alice.post("/api/conversations", headers=alice_headers, json={"title": "Alice research"})
        cid = conversation.json()["id"]
        assert bob.get("/api/conversations").json() == []
        assert bob.get(f"/api/conversations/{cid}/messages").status_code == 404
        assert bob.post(f"/api/conversations/{cid}/chat", json=query, headers=bob_headers).status_code == 404
        assert bob.delete(f"/api/conversations/{cid}", headers=bob_headers).status_code == 404
        answer = alice.post(f"/api/conversations/{cid}/chat", headers=alice_headers, json=query)
        assert answer.status_code == 200, answer.text
        report_path = f"/api/reports/messages/{answer.json()['id']}/pdf"
        assert alice.get(report_path).content.startswith(b"%PDF-")
        assert bob.get(report_path).status_code == 404

        alice_stats = alice.get("/api/analytics/overview").json()
        bob_stats = bob.get("/api/analytics/overview").json()
        assert (alice_stats["total_documents"], alice_stats["total_answers"], alice_stats["total_chunks"]) == (1, 1, 1)
        assert (bob_stats["total_documents"], bob_stats["total_answers"], bob_stats["total_chunks"]) == (2, 0, 1)

        active_request = {"question": "What evidence is available?", "top_k": 1, "request_id": str(uuid4())}
        stream_path = f"/api/conversations/{cid}/research/stream"
        with TestClient(app, base_url="http://localhost") as anonymous:
            assert anonymous.post(stream_path, json=active_request).status_code == 401
        assert alice.post(stream_path, json=active_request).status_code == 403
        assert bob.post(stream_path, json=active_request, headers=bob_headers).status_code == 404

        def events(response):
            assert response.status_code == 200, response.text
            return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]

        first = events(alice.post(stream_path, json=active_request, headers=alice_headers))
        assert first[0]["type"] == "research_started"
        assert first[-1]["type"] == "final", first[-1]
        assert first[-1]["message"]["response_data"]["verification_status"] == "passed"
        replay = events(alice.post(stream_path, json=active_request, headers=alice_headers))
        assert len(replay) == 1 and replay[0]["replayed"]
        assert replay[0]["message"]["id"] == first[-1]["message"]["id"]
        assert len(alice.get(f"/api/conversations/{cid}/messages").json()) == 4

        with SessionLocal() as db:
            assert db.scalar(select(Document.owner_id).where(Document.id == bob_doc)) == bob_id
            key_args = (db, query["question"], "quick", None, 1, cid)
            alice_key = cache_service.build_cache_key(*key_args, owner_id=alice_id)
            bob_key = cache_service.build_cache_key(*key_args, owner_id=bob_id)
            assert cache_service.get_cached_response(alice_key)["answer"] == "Alice finding [S1]"
            assert cache_service.get_cached_response(bob_key) is None
            raw_token = alice.cookies.get(auth_service.COOKIE_NAME)
            assert db.get(UserSession, auth_service.digest(raw_token)) is not None

        assert alice.post(f"/api/documents/{alice_doc}/index", headers=alice_headers).status_code == 200
        with SessionLocal() as db:
            refreshed_key = cache_service.build_cache_key(
                db, query["question"], "quick", None, 1, cid, owner_id=alice_id,
            )
            assert refreshed_key != alice_key
            assert cache_service.get_cached_response(refreshed_key) is None
