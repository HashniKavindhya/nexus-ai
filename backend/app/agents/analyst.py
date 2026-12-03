
from app.agents.researcher import (
    generate_draft
)

from app.prompts.agent_prompts import (
    ANALYSIS_PROMPT
)


def analyst_node(state):

    return generate_draft(
        state=state,
        system_prompt=ANALYSIS_PROMPT,
        agent_name="Analysis Agent"
    )
