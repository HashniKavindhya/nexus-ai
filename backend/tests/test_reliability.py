from types import SimpleNamespace

import pytest
from google.genai import errors, types

from app.services import execution, llm_service


@pytest.fixture
def generation(monkeypatch):
    clock = SimpleNamespace(now=100)
    monkeypatch.setattr(llm_service, "monotonic", lambda: clock.now)
    monkeypatch.setattr(llm_service, "uniform", lambda *_: 0)
    monkeypatch.setattr(llm_service, "circuits", llm_service.ModelCircuits())
    monkeypatch.setattr(llm_service, "LLM_MODEL", "primary")
    monkeypatch.setattr(execution, "LLM_MODEL", "primary")
    monkeypatch.setattr(llm_service, "LLM_RETRIES", 1)
    monkeypatch.setattr(llm_service, "LLM_BREAKER_THRESHOLD", 2)
    monkeypatch.setattr(llm_service, "LLM_COOLDOWN_SECONDS", 10)
    monkeypatch.setattr(llm_service, "get_candidate_models", lambda: ["primary", "backup"])
    attempts, failures = [], {}

    def call(model, contents, config):
        attempts.append(model)
        assert config.http_options.retry_options.attempts == 1
        if failures.get(model):
            code = failures[model].pop(0)
            raise errors.APIError(code, {"error": {"message": "mocked provider failure"}})
        return SimpleNamespace(text="answer", model_version=model + "-deployed")

    monkeypatch.setattr(llm_service, "get_llm_client", lambda: SimpleNamespace(
        models=SimpleNamespace(generate_content=call),
    ))
    return clock, attempts, failures


def generate(run):
    return llm_service.generate_with_fallback("test prompt", types.GenerateContentConfig(), execution=run)


def test_retry_fallback_and_actual_model(generation):
    _, attempts, failures = generation
    failures["primary"] = [503, 503]
    run = execution.Execution()
    assert generate(run) == "answer"
    assert attempts == ["primary", "primary", "backup"]
    assert run.metadata()["answer_model"] == "backup-deployed"
    assert run.metadata()["configured_model"] == "primary"
    assert run.metadata()["generation_attempts"] == 3
    assert run.metadata()["successful_calls"] == 1
    assert run.metadata()["fallback_count"] == 1
    assert run.metadata()["models_attempted"] == ["primary", "backup"]


def test_quota_cooldown_and_half_open_probe(generation):
    clock, attempts, failures = generation
    failures["primary"] = [429]
    assert generate(execution.Execution()) == "answer"
    assert generate(execution.Execution()) == "answer"
    assert attempts == ["primary", "backup", "backup"]
    clock.now += 11
    assert llm_service.circuits.acquire("primary")[0] is True
    assert llm_service.circuits.acquire("primary")[0] is False
    llm_service.circuits.finish("primary", 503)
    assert llm_service.circuits.acquire("primary")[0] is False
    clock.now += 11
    assert generate(execution.Execution()) == "answer"
    assert attempts[-1] == "primary"


def test_budget_and_cancel_prevent_another_provider_call(generation, monkeypatch):
    _, attempts, failures = generation
    monkeypatch.setattr(execution, "LLM_MAX_ATTEMPTS", 1)
    failures["primary"] = [503]
    with pytest.raises(execution.GenerationUnavailable):
        generate(execution.Execution())
    assert attempts == ["primary"]

    cancelled = execution.Execution()
    cancelled.cancelled.set()
    with pytest.raises(execution.ExecutionStopped):
        generate(cancelled)
    assert attempts == ["primary"]


def test_non_transient_error_does_not_fallback(generation):
    _, attempts, failures = generation
    failures["primary"] = [400]
    with pytest.raises(execution.GenerationUnavailable) as error:
        generate(execution.Execution())
    assert error.value.status_code == 502
    assert attempts == ["primary"]
