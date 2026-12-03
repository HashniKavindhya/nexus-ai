
from app.config import LLM_MODEL

from app.schemas import LLMAnswer

from app.services.citation_service import (
    validate_citations
)

from app.agents.state import add_activity


def reporter_node(state):

    citations = []

    insufficient_evidence = True

    if not state.get("source_map"):

        answer = (
            "No indexed document evidence was found. "
            "Upload and index relevant documents first."
        )

        verification_status = "not_applicable"

    elif not state.get("approved", False):

        answer = (
            "The generated research answer could not "
            "pass verification. The available evidence "
            "or generated response requires further review."
        )

        verification_status = "failed"

    else:

        draft = LLMAnswer.model_validate(
            state["draft"]
        )

        citations = validate_citations(
            draft,
            state["source_map"]
        )

        answer = draft.answer

        insufficient_evidence = (
            draft.insufficient_evidence
        )

        verification_status = "passed"

    activity = add_activity(
        state,
        "Report Agent",
        "Prepared final research response"
    )

    result = {

        "question": state["question"],

        "answer": answer,

        "citations": citations,

        "insufficient_evidence": (
            insufficient_evidence
        ),

        "retrieved_chunks": len(
            state.get("source_map", {})
        ),

        "model": LLM_MODEL,

        "objective": state["objective"],

        "research_tasks": (
            state["research_tasks"]
        ),

        "verification_status": (
            verification_status
        ),

        "revision_count": state.get(
            "revision_count", 0
        ),

        "llm_calls": state.get(
            "llm_calls", 0
        ),

        "agent_activity": activity
    }

    return {
        "result": result,
        "activity": activity
    }
