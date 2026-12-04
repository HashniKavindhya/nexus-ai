
from langgraph.graph import (
    StateGraph,
    START,
    END
)

from app.config import (
    AGENT_RECURSION_LIMIT
)

from app.agents.state import AgentState

from app.agents.planner import planner_node

from app.agents.retriever import (
    retrieve_evidence
)

from app.agents.researcher import (
    researcher_node
)

from app.agents.analyst import analyst_node

from app.agents.verifier import verifier_node

from app.agents.reporter import reporter_node

from app.agents.supervisor import (
    route_after_retrieval,
    route_after_verification,
    route_after_revision,
    revision_node
)


def build_research_graph(db, *, owner_id):

    graph = StateGraph(AgentState)

    # Bind the current database session
    def retrieval_node(state):

        return retrieve_evidence(
            state,
            db,
            owner_id=owner_id
        )

    # Register all nodes

    graph.add_node(
        "planner",
        planner_node
    )

    graph.add_node(
        "retriever",
        retrieval_node
    )

    graph.add_node(
        "researcher",
        researcher_node
    )

    graph.add_node(
        "analyst",
        analyst_node
    )

    graph.add_node(
        "verifier",
        verifier_node
    )

    graph.add_node(
        "revision",
        revision_node
    )

    graph.add_node(
        "reporter",
        reporter_node
    )

    # Initial execution path

    graph.add_edge(
        START,
        "planner"
    )

    graph.add_edge(
        "planner",
        "retriever"
    )

    # Choose research or analysis

    graph.add_conditional_edges(
        "retriever",
        route_after_retrieval,
        {
            "researcher": "researcher",
            "analyst": "analyst",
            "reporter": "reporter"
        }
    )

    # Verify generated answers

    graph.add_edge(
        "researcher",
        "verifier"
    )

    graph.add_edge(
        "analyst",
        "verifier"
    )

    # Decide whether to revise

    graph.add_conditional_edges(
        "verifier",
        route_after_verification,
        {
            "revision": "revision",
            "reporter": "reporter"
        }
    )

    # Route revisions to the correct agent

    graph.add_conditional_edges(
        "revision",
        route_after_revision,
        {
            "researcher": "researcher",
            "analyst": "analyst"
        }
    )

    graph.add_edge(
        "reporter",
        END
    )

    return graph.compile()


def run_research(
    db,
    question,
    document_id=None,
    top_k=5,
    *,
    owner_id
):

    graph = build_research_graph(db, owner_id=owner_id)

    initial_state = {

        "question": question,

        "document_id": document_id,

        "top_k": top_k,

        "revision_count": 0,

        "llm_calls": 0,

        "approved": False,

        "verification_feedback": "",

        "activity": []
    }

    final_state = graph.invoke(
        initial_state,
        config={
            "recursion_limit": (
                AGENT_RECURSION_LIMIT
            )
        }
    )

    return final_state["result"]
