"""Gemini generation with per-model circuit state and bounded provider calls."""

import logging
from dataclasses import dataclass
from functools import lru_cache
from random import uniform
from threading import Lock
from time import monotonic

import httpx
from google import genai
from google.genai import errors, types

from app.config import (
    GEMINI_API_KEY, LLM_MODEL, LLM_FALLBACK_MODELS, LLM_MAX_OUTPUT_TOKENS,
    LLM_FALLBACK_ENABLED, LLM_TIMEOUT_SECONDS, LLM_RETRIES, LLM_COOLDOWN_SECONDS,
    LLM_BREAKER_THRESHOLD,
)
from app.schemas import LLMAnswer
from app.services.execution import Execution, GenerationUnavailable

logger = logging.getLogger(__name__)
TRANSIENT = {408, 429, 500, 502, 503, 504}


@dataclass
class Circuit:
    failures: int = 0
    until: float = 0
    probing: bool = False
    last_status: int = 503


class ModelCircuits:
    def __init__(self):
        self.models: dict[str, Circuit] = {}
        self.lock = Lock()
        self.last_success = None

    def acquire(self, model):
        with self.lock:
            circuit = self.models.setdefault(model, Circuit())
            if circuit.until > monotonic() or circuit.probing:
                return False, circuit.last_status
            circuit.probing = circuit.until > 0
            return True, circuit.last_status

    def finish(self, model, status):
        with self.lock:
            circuit = self.models[model]
            if status is None:
                circuit.failures = 0
                circuit.until = 0
                self.last_success = monotonic()
            elif status in TRANSIENT:
                circuit.failures += 1
                circuit.last_status = status
                if status == 429 or circuit.probing or circuit.failures >= LLM_BREAKER_THRESHOLD:
                    circuit.until = monotonic() + LLM_COOLDOWN_SECONDS
            circuit.probing = False

    def observed_health(self):
        if not GEMINI_API_KEY:
            return "unconfigured"
        with self.lock:
            states = [self.models.get(model) for model in get_candidate_models()]
            if all(state and state.until > monotonic() for state in states):
                return "cooldown"
            if self.last_success is not None and monotonic() - self.last_success < 300:
                return "recent_success"
            return "unverified"


circuits = ModelCircuits()


@lru_cache(maxsize=1)
def get_llm_client():
    if not GEMINI_API_KEY:
        raise GenerationUnavailable()
    return genai.Client(api_key=GEMINI_API_KEY)


def get_candidate_models():
    models = [LLM_MODEL]
    if LLM_FALLBACK_ENABLED:
        models.extend(LLM_FALLBACK_MODELS)
    return list(dict.fromkeys(models))


def generate_with_fallback(prompt, config, *, execution=None, stage="answer", parse=str):
    execution = execution if execution is not None else Execution()
    client = get_llm_client()
    statuses = []
    for model in get_candidate_models():
        for retry in range(LLM_RETRIES + 1):
            remaining = execution.before_attempt()
            eligible, blocked_status = circuits.acquire(model)
            if not eligible:
                statuses.append(blocked_status)
                break

            attempt = {
                "stage": stage, "model": model, "model_version": None,
                "fallback": model != LLM_MODEL, "outcome": "error",
            }
            execution.attempts.append(attempt)
            status = 400
            try:
                options = types.HttpOptions(
                    timeout=max(1, int(min(remaining, LLM_TIMEOUT_SECONDS) * 1000)),
                    retry_options=types.HttpRetryOptions(attempts=1),
                )
                response = client.models.generate_content(
                    model=model, contents=prompt,
                    config=config.model_copy(update={"http_options": options}),
                )
                status = None
                attempt["model_version"] = getattr(response, "model_version", None)
                if not response.text:
                    raise GenerationUnavailable(502)
                result = parse(response.text)
                attempt["outcome"] = "success"
                execution.remaining()
                return result
            except errors.APIError as error:
                status = error.code
                if status not in TRANSIENT:
                    raise GenerationUnavailable(502) from error
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                status = 504
            finally:
                circuits.finish(model, status)
                logger.info("generation_stage=%s model=%s outcome=%s provider_status=%s",
                            stage, model, attempt["outcome"], status)

            attempt["status"] = status
            statuses.append(status)
            if status == 429 or retry == LLM_RETRIES:
                break
            delay = uniform(0, min(2.0, 0.25 * 2 ** retry))
            execution.cancelled.wait(min(delay, execution.remaining()))
    raise GenerationUnavailable(429 if statuses and all(s == 429 for s in statuses) else 503)


def generate_structured(prompt, system_prompt, schema, *, execution=None, stage="answer"):
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        response_mime_type="application/json",
        response_schema=schema,
        max_output_tokens=LLM_MAX_OUTPUT_TOKENS,
    )
    return generate_with_fallback(
        prompt, config, execution=execution, stage=stage, parse=schema.model_validate_json,
    )


def generate_structured_answer(prompt, system_prompt, *, execution=None, stage="answer"):
    return generate_structured(
        prompt, system_prompt, LLMAnswer, execution=execution, stage=stage,
    )
