
from app.config import MAX_RESEARCH_TASKS

from app.schemas import ResearchPlan

from app.services.llm_service import (
    generate_structured
)

from app.prompts.agent_prompts import (
    PLANNER_PROMPT
)

from app.agents.state import add_activity


def planner_node(state, *, execution):

    question = state["question"]

    plan = generate_structured(
        prompt=question,
        system_prompt=PLANNER_PROMPT,
        schema=ResearchPlan,
        execution=execution,
        stage="planner"
    )

    tasks = [
        task.strip()[:500]
        for task in plan.tasks
        if task.strip()
    ]

    tasks = list(dict.fromkeys(tasks))

    tasks = tasks[:MAX_RESEARCH_TASKS]

    if not tasks:
        tasks = [question]

    return {

        "objective": plan.objective,

        "research_tasks": tasks,

        "requires_analysis": (
            plan.requires_analysis
        ),

        "llm_calls": (
            state.get("llm_calls", 0) + 1
        ),

        "activity": add_activity(
            state,
            "Planner Agent",
            f"Created {len(tasks)} research tasks"
        )
    }
