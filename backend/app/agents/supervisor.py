
from app.config import MAX_AGENT_REVISIONS

from app.agents.state import add_activity


def route_after_retrieval(state):

    if not state.get("source_map"):

        return "reporter"

    if state.get("requires_analysis"):

        return "analyst"

    return "researcher"


def route_after_verification(state):

    if state.get("approved"):

        return "reporter"

    if (
        state.get("revision_count", 0)
        >= MAX_AGENT_REVISIONS
    ):

        return "reporter"

    return "revision"


def revision_node(state):

    return {

        "revision_count": (
            state.get("revision_count", 0) + 1
        ),

        "activity": add_activity(
            state,
            "Supervisor",
            "Requested answer revision"
        )
    }


def route_after_revision(state):

    if state.get("requires_analysis"):

        return "analyst"

    return "researcher"
