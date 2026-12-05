"""Request-scoped generation accounting and cooperative execution limits."""

from dataclasses import dataclass, field
from threading import Event
from time import monotonic

from app.config import LLM_MAX_ATTEMPTS, LLM_MODEL, WORKFLOW_TIMEOUT_SECONDS


class ExecutionStopped(Exception):
    pass


class GenerationUnavailable(Exception):
    def __init__(self, status_code=503):
        self.status_code = status_code
        messages = {
            429: "AI provider quota exceeded. Try again after the cooldown.",
            502: "AI provider returned an unusable response.",
            504: "The AI execution timed out.",
        }
        super().__init__(messages.get(status_code, "AI generation temporarily unavailable."))


@dataclass
class Execution:
    cancelled: Event = field(default_factory=Event)
    started: float = field(default_factory=monotonic)
    attempts: list[dict] = field(default_factory=list)

    def time_left(self):
        return WORKFLOW_TIMEOUT_SECONDS - (monotonic() - self.started)

    def remaining(self):
        if self.cancelled.is_set():
            raise ExecutionStopped()
        remaining = self.time_left()
        if remaining <= 0:
            raise GenerationUnavailable(504)
        return remaining

    def before_attempt(self):
        remaining = self.remaining()
        if len(self.attempts) >= LLM_MAX_ATTEMPTS:
            raise GenerationUnavailable()
        return remaining

    def metadata(self):
        successful = [attempt for attempt in self.attempts if attempt["outcome"] == "success"]
        return {
            "configured_model": LLM_MODEL,
            "answer_model": next(
                (attempt["model_version"] or attempt["model"] for attempt in reversed(successful)
                 if attempt["stage"] in {"answer", "citation_repair", "researcher", "analyst"}),
                None,
            ),
            "models_used": list(dict.fromkeys(a["model_version"] or a["model"] for a in successful)),
            "models_attempted": list(dict.fromkeys(a["model"] for a in self.attempts)),
            "generation_attempts": len(self.attempts),
            "successful_calls": len(successful),
            "fallback_count": sum(a["fallback"] for a in successful),
            "generation_stages": [dict(attempt) for attempt in self.attempts],
            "duration_ms": round((monotonic() - self.started) * 1000),
        }
