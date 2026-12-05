"""Authenticated progress delivery and idempotent transcript persistence."""

import asyncio
from datetime import UTC, datetime
from hashlib import sha256
import json
import logging
from threading import Lock

from fastapi import HTTPException
from sqlalchemy import func, select

from app.agents.workflow import run_research
from app.config import MAX_RESEARCH_STREAMS
from app.database import SessionLocal
from app.models import Conversation, Message
from app.schemas import MessageResponse
from app.services.cache_service import build_cache_key, cache_response, get_cached_response
from app.services.conversation_service import (
    build_contextual_question, get_recent_messages, save_conversation_exchange, validate_exchange,
)
from app.services.execution import Execution, ExecutionStopped, GenerationUnavailable
from app.services.ownership import owned_or_404

logger = logging.getLogger(__name__)
active = {}
active_lock = Lock()
TERMINAL = {"final", "error", "cancelled"}


def cancel_research(owner_id, conversation_id, request_id):
    with active_lock:
        execution = active.get((owner_id, conversation_id, request_id))
        if execution is not None:
            execution.cancelled.set()
    return execution is not None


def encode_event(event):
    return f"data: {json.dumps({'timestamp': datetime.now(UTC).isoformat(), **event})}\n\n"


def final_event(message, *, replayed=False):
    data = MessageResponse.model_validate(message).model_dump(mode="json")
    if replayed:
        data["response_data"]["provider_attempts_this_request"] = 0
    return {"type": "final", "message": data, "replayed": replayed}


def produce_events(conversation_id, request, owner_id, execution, emit):
    try:
        with SessionLocal() as db:
            owned_or_404(db, Conversation, conversation_id, owner_id)
            signature = sha256(request.model_dump_json(exclude={"request_id"}).encode()).hexdigest()
            key_bytes = sha256(f"{conversation_id}:{request.request_id}".encode()).digest()[:8]
            lock_key = int.from_bytes(key_bytes, "big", signed=True)
            if not db.scalar(select(func.pg_try_advisory_xact_lock(lock_key))):
                raise HTTPException(409, "Research request is still running. Reconnect shortly.")
            previous = db.scalar(select(Message).where(
                Message.conversation_id == conversation_id, Message.request_id == request.request_id,
            ))
            if previous is not None:
                if previous.response_data["request_signature"] != signature:
                    raise HTTPException(409, "Research request ID was already used with different inputs.")
                emit(final_event(previous, replayed=True))
                return

            question = validate_exchange(db, conversation_id, request, owner_id)
            execution.remaining()
            emit({"type": "research_started"})
            contextual = build_contextual_question(question, get_recent_messages(db, conversation_id))
            key = build_cache_key(
                db, contextual, "research", request.document_id, request.top_k, conversation_id, owner_id=owner_id,
            )
            original = get_cached_response(key)
            cached = original is not None
            if cached:
                emit({"type": "cache_hit"})
            else:
                original = run_research(
                    db, contextual, request.document_id, request.top_k,
                    owner_id=owner_id, execution=execution, on_progress=emit,
                )
            result = {
                **original, "question": question, "request_signature": signature,
                "provider_attempts_this_request": 0 if cached else original["generation_attempts"],
                "request_duration_ms": execution.metadata()["duration_ms"],
            }
            execution.remaining()
            message = save_conversation_exchange(
                db, conversation_id, question, result, "research", cached=cached, request_id=request.request_id,
            )
            if not cached:
                cache_response(key, {**original, "question": question})
            emit(final_event(message))
    except ExecutionStopped:
        emit({"type": "cancelled"})
    except (HTTPException, GenerationUnavailable) as error:
        emit({"type": "error", "status": error.status_code,
              "message": error.detail if isinstance(error, HTTPException) else str(error)})
    except Exception as error:
        logger.error("research_stream_failure=%s request_id=%s", type(error).__name__, request.request_id)
        emit({"type": "error", "status": 500, "message": "Research could not finish. Reconnect to check its result."})
    finally:
        metrics = execution.metadata()
        logger.info("research_stream_finished request_id=%s duration_ms=%s generation_attempts=%s cancelled=%s",
                    request.request_id, metrics["duration_ms"], metrics["generation_attempts"], execution.cancelled.is_set())


async def research_events(http_request, conversation_id, request, owner_id):
    key = (owner_id, conversation_id, request.request_id)
    execution = Execution()
    with active_lock:
        busy = key in active or len(active) >= MAX_RESEARCH_STREAMS
        if not busy:
            active[key] = execution
    if busy:
        yield encode_event({"type": "error", "status": 409, "message": "Research is busy. Reconnect shortly."})
        return

    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def emit(event):
        if not loop.is_closed():
            loop.call_soon_threadsafe(queue.put_nowait, {
                "timestamp": datetime.now(UTC).isoformat(), **event,
            })

    def worker():
        try:
            produce_events(conversation_id, request, owner_id, execution, emit)
        finally:
            with active_lock:
                active.pop(key, None)

    task = asyncio.create_task(asyncio.to_thread(worker))
    completed = False
    try:
        while not await http_request.is_disconnected():
            try:
                event = await asyncio.wait_for(queue.get(), timeout=max(0.001, min(1, execution.time_left())))
            except TimeoutError:
                if execution.time_left() <= 0:
                    execution.cancelled.set()
                    yield encode_event({"type": "error", "status": 504, "message": str(GenerationUnavailable(504))})
                    return
                if task.done() and queue.empty():
                    break
                yield ": keepalive\n\n"
                continue
            completed = event["type"] in TERMINAL
            yield encode_event(event)
            if completed:
                return
    finally:
        if not completed:
            execution.cancelled.set()
