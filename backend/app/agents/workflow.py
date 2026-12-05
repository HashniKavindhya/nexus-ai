from contextlib import closing

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from app.agents.analyst import analyst_node
from app.agents.planner import planner_node
from app.agents.reporter import reporter_node
from app.agents.researcher import researcher_node
from app.agents.retriever import retrieve_evidence
from app.agents.state import AgentState
from app.agents.supervisor import (
    revision_node, route_after_retrieval, route_after_revision, route_after_verification,
)
from app.agents.verifier import verifier_node
from app.config import AGENT_RECURSION_LIMIT
from app.services.execution import Execution


def build_research_graph(db, *, owner_id, execution):
    graph = StateGraph(AgentState)

    def tracked(stage, node):
        def run(state):
            execution.remaining()
            writer = get_stream_writer()
            if stage == "revision":
                writer({"type": "revision_requested", "stage": stage})
            writer({"type": "stage_started", "stage": stage})
            result = node(state)
            execution.remaining()
            writer({"type": "stage_completed", "stage": stage})
            return result
        return run

    nodes = {
        "planner": lambda state: planner_node(state, execution=execution),
        "retriever": lambda state: retrieve_evidence(state, db, owner_id=owner_id),
        "researcher": lambda state: researcher_node(state, execution=execution),
        "analyst": lambda state: analyst_node(state, execution=execution),
        "verifier": lambda state: verifier_node(state, execution=execution),
        "revision": revision_node,
        "reporter": reporter_node,
    }
    for stage, node in nodes.items():
        graph.add_node(stage, tracked(stage, node))

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "retriever")
    graph.add_conditional_edges("retriever", route_after_retrieval, ["researcher", "analyst", "reporter"])
    graph.add_edge("researcher", "verifier")
    graph.add_edge("analyst", "verifier")
    graph.add_conditional_edges("verifier", route_after_verification, ["revision", "reporter"])
    graph.add_conditional_edges("revision", route_after_revision, ["researcher", "analyst"])
    graph.add_edge("reporter", END)
    return graph.compile()


def run_research(db, question, document_id=None, top_k=5, *, owner_id, execution=None, on_progress=None):
    execution = execution if execution is not None else Execution()
    graph = build_research_graph(db, owner_id=owner_id, execution=execution)
    initial_state = {
        "question": question, "document_id": document_id, "top_k": top_k,
        "revision_count": 0, "llm_calls": 0, "approved": False,
        "verification_feedback": "", "activity": [],
    }
    result = None
    # Graph state includes document excerpts and draft answers. Keep traces local.
    with tracing_context(enabled=False), closing(graph.stream(
        initial_state,
        config={"recursion_limit": AGENT_RECURSION_LIMIT},
        stream_mode=["custom", "updates"],
    )) as events:
        for mode, payload in events:
            if mode == "custom" and on_progress is not None:
                on_progress(payload)
            elif mode == "updates" and "reporter" in payload:
                result = payload["reporter"]["result"]
            execution.remaining()
    if result is None:
        raise RuntimeError("Research graph ended before reporting")
    metadata = execution.metadata()
    if result["verification_status"] != "passed":
        metadata["answer_model"] = None
    return {
        **result, **metadata, "model": metadata["answer_model"] or metadata["configured_model"],
        "llm_calls": metadata["successful_calls"], "citation_repairs": 0,
    }
