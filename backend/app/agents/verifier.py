
from app.schemas import (
    LLMAnswer,
    VerificationResult
)

from app.services.citation_service import (
    validate_citations
)

from app.services.llm_service import (
    generate_structured
)

from app.prompts.agent_prompts import (
    VERIFICATION_PROMPT
)

from app.agents.state import add_activity


def verifier_node(state, *, execution):

    draft = LLMAnswer.model_validate(
        state["draft"]
    )

    # First: deterministic citation checks

    try:

        validate_citations(
            draft,
            state["source_map"]
        )

    except ValueError as error:

        return {

            "approved": False,

            "verification_status": "failed",

            "verification_feedback": str(error),

            "activity": add_activity(
                state,
                "Verification Agent",
                "Citation validation failed"
            )
        }

    # Second: LLM-based evidence verification

    prompt = f"""
USER QUESTION:
{state["question"]}

AVAILABLE DOCUMENT EVIDENCE:
{state["context"]}

DRAFT ANSWER:
{draft.answer}

DECLARED CITATIONS:
{draft.citations}

INSUFFICIENT EVIDENCE:
{draft.insufficient_evidence}

Review the answer against the evidence.
"""

    review = generate_structured(
        prompt=prompt,
        system_prompt=VERIFICATION_PROMPT,
        schema=VerificationResult,
        execution=execution,
        stage="verifier"
    )

    approved = (
        review.approved
        and not review.issues
    )

    feedback = "\n".join(
        [review.feedback, *review.issues]
    )

    return {

        "approved": approved,

        "verification_status": (
            "passed" if approved else "failed"
        ),

        "verification_feedback": feedback,

        "llm_calls": (
            state.get("llm_calls", 0) + 1
        ),

        "activity": add_activity(
            state,
            "Verification Agent",
            (
                "Answer passed evidence review"
                if approved
                else "Answer requires revision"
            )
        )
    }
