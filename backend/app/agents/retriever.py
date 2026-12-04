
from app.config import MAX_AGENT_EVIDENCE

from app.services.retrieval_service import (
    semantic_search
)

from app.services.context_service import (
    build_context
)

from app.agents.state import add_activity


def retrieve_evidence(state, db, *, owner_id):

    unique_results = {}

    tasks = state["research_tasks"]

    result_groups = []

    for task in tasks:

        results = semantic_search(
            db=db,
            question=task,
            top_k=state.get("top_k", 5),
            document_id=state.get("document_id"),
            owner_id=owner_id
        )

        result_groups.append(results)

    # Round-robin selection across research tasks
    max_group_size = max(
        (len(group) for group in result_groups),
        default=0
    )

    for position in range(max_group_size):

        for group in result_groups:

            if position >= len(group):
                continue

            result = group[position]

            chunk_id = result["chunk_id"]

            if chunk_id not in unique_results:

                unique_results[chunk_id] = result

            if len(unique_results) >= MAX_AGENT_EVIDENCE:
                break

        if len(unique_results) >= MAX_AGENT_EVIDENCE:
            break

    evidence = list(unique_results.values())

    context, source_map = build_context(
        evidence
    )

    return {

        "evidence": list(source_map.values()),

        "context": context,

        "source_map": source_map,

        "activity": add_activity(
            state,
            "Retrieval Agent",
            f"Collected {len(source_map)} evidence chunks"
        )
    }
