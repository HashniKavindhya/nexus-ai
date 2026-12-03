
from typing import TypedDict, Any


class AgentState(TypedDict, total=False):

    # User request
    question: str
    document_id: int | None
    top_k: int

    # Research planning
    objective: str
    research_tasks: list[str]
    requires_analysis: bool

    # Retrieved information
    evidence: list[dict[str, Any]]
    context: str
    source_map: dict[str, Any]

    # Generated answer
    draft: dict[str, Any]

    # Verification
    approved: bool
    verification_feedback: str
    verification_status: str

    # Execution control
    revision_count: int
    llm_calls: int

    # Agent execution history
    activity: list[dict[str, str]]

    # Final result
    result: dict[str, Any]


def add_activity(state, agent, message):

    return [
        *state.get("activity", []),
        {
            "agent": agent,
            "status": "completed",
            "message": message
        }
    ]
