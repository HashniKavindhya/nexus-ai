
from app.services.llm_service import (
    generate_structured_answer
)

from app.prompts.agent_prompts import (
    RESEARCH_PROMPT
)

from app.agents.state import add_activity


def generate_draft(
    state,
    system_prompt,
    agent_name,
    *,
    execution,
    stage
):

    question = state["question"]

    tasks = "\n".join(
        state["research_tasks"]
    )

    previous_draft = (
        state.get("draft", {}).get("answer", "")
    )

    feedback = state.get(
        "verification_feedback",
        ""
    )

    prompt = f"""
RESEARCH QUESTION:
{question}

RESEARCH TASKS:
{tasks}

DOCUMENT EVIDENCE:
{state["context"]}

PREVIOUS DRAFT:
{previous_draft or "No previous draft"}

VERIFICATION FEEDBACK:
{feedback or "No previous feedback"}

Produce a grounded answer with accurate citations.
Correct any issues identified in the feedback.
"""

    answer = generate_structured_answer(
        prompt=prompt,
        system_prompt=system_prompt,
        execution=execution,
        stage=stage
    )

    return {

        "draft": answer.model_dump(),

        "llm_calls": (
            state.get("llm_calls", 0) + 1
        ),

        "activity": add_activity(
            state,
            agent_name,
            "Generated research findings"
        )
    }


def researcher_node(state, *, execution):

    return generate_draft(
        state=state,
        system_prompt=RESEARCH_PROMPT,
        agent_name="Research Agent",
        execution=execution,
        stage="researcher"
    )
