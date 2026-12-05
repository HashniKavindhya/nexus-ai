import asyncio
import json
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

from app.agents import planner, researcher, retriever, verifier
from app.agents.workflow import run_research
from app.schemas import LLMAnswer, ResearchPlan, VerificationResult
from app.services import research_stream


def test_real_graph_progress_and_explicit_cross_stage_tracking(monkeypatch):
    progress = []
    source = {
        "chunk_id": 1, "document_id": 1, "title": "Example", "filename": "a.pdf",
        "page_number": 1, "text": "Evidence", "similarity": 1.0,
    }

    def mock_stage(stage, execution, result):
        execution.attempts.append({
            "stage": stage, "model": "configured-" + stage, "model_version": "actual-" + stage,
            "outcome": "success", "fallback": False,
        })
        return result

    monkeypatch.setattr(planner, "generate_structured", lambda stage, execution, **_: mock_stage(
        stage, execution, ResearchPlan(objective="Objective", tasks=["Task"], requires_analysis=False)
    ))
    monkeypatch.setattr(retriever, "semantic_search", lambda **_: [source])
    monkeypatch.setattr(researcher, "generate_structured_answer", lambda stage, execution, **_: mock_stage(
        stage, execution, LLMAnswer(answer="Evidence [S1]", citations=["S1"], insufficient_evidence=False)
    ))
    monkeypatch.setattr(verifier, "generate_structured", lambda stage, execution, **_: mock_stage(
        stage, execution, VerificationResult(approved=True, issues=[], feedback="OK")
    ))

    result = run_research(None, "What did it say?", owner_id=7, on_progress=progress.append)
    assert [(event["stage"], event["type"]) for event in progress] == [
        (stage, event) for stage in ("planner", "retriever", "researcher", "verifier", "reporter")
        for event in ("stage_started", "stage_completed")
    ]
    assert result["model"] == "actual-researcher"
    assert result["models_used"] == ["actual-planner", "actual-researcher", "actual-verifier"]
    assert result["successful_calls"] == 3
    assert result["verification_status"] == "passed"
    assert result["citations"][0]["chunk_id"] == 1
    assert all(set(event) == {"type", "stage"} for event in progress)


def test_close_and_disconnected_clients_cancel_worker(monkeypatch):
    stopped = Event()
    request = SimpleNamespace(request_id=uuid4())

    def produce(conversation_id, payload, owner, execution, emit):
        emit({"type": "research_started"})
        if execution.cancelled.wait(2):
            stopped.set()

    monkeypatch.setattr(research_stream, "produce_events", produce)

    async def scenario():
        sent = False

        async def disconnected():
            return sent

        stream = research_stream.research_events(SimpleNamespace(is_disconnected=disconnected), 1, request, 7)
        assert "research_started" in await anext(stream)
        sent = True
        assert await anext(stream, None) is None
        assert await asyncio.to_thread(stopped.wait, 2)

    asyncio.run(scenario())


def test_explicit_cancellation_emits_terminal_event(monkeypatch):
    request = SimpleNamespace(request_id=uuid4())

    def produce(conversation_id, payload, owner, execution, emit):
        emit({"type": "research_started"})
        if execution.cancelled.wait(2):
            emit({"type": "cancelled"})

    monkeypatch.setattr(research_stream, "produce_events", produce)

    async def scenario():
        async def connected():
            return False

        stream = research_stream.research_events(SimpleNamespace(is_disconnected=connected), 1, request, 7)
        await anext(stream)
        assert not research_stream.cancel_research(8, 1, request.request_id)
        assert research_stream.cancel_research(7, 1, request.request_id)
        event = json.loads((await anext(stream)).removeprefix("data: "))
        assert event["type"] == "cancelled"
        assert "timestamp" in event
        assert await anext(stream, None) is None

    asyncio.run(scenario())
