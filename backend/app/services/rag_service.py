
from app.config import (
    RAG_TOP_K,
    LLM_MODEL
)

from app.services.retrieval_service import (
    semantic_search
)

from app.services.context_service import (
    build_context
)

from app.services.llm_service import (
    generate_structured_answer
)

from app.services.citation_service import (
    validate_citations
)

from app.prompts.rag_prompts import (
    RAG_SYSTEM_PROMPT,
    build_rag_prompt
)

import logging

from app.services.citation_repair_service import (
    validate_or_repair
)

from app.services.llm_service import (
    reset_used_models,
    get_used_models
)

logger = logging.getLogger(__name__)


def answer_question(
    db,
    question,
    top_k=RAG_TOP_K,
    document_id=None,
    *,
    owner_id
):
    reset_used_models()

    # 1. Retrieve relevant document passages

    results = semantic_search(
        db=db,
        question=question,
        top_k=top_k,
        document_id=document_id,
        owner_id=owner_id
    )

    # 2. Handle missing documents

    if not results:

        return {
            "question": question,
            "answer": (
                "No indexed document evidence "
                "was found. Upload and index a "
                "relevant document first."
            ),
            "citations": [],
            "insufficient_evidence": True,
            "retrieved_chunks": 0,
            "model": LLM_MODEL
        }

    # 3. Construct the context

    context, source_map = build_context(
        results
    )

    if not source_map:

        return {
            "question": question,
            "answer": "No usable evidence was found.",
            "citations": [],
            "insufficient_evidence": True,
            "retrieved_chunks": 0,
            "model": LLM_MODEL
        }

    # 4. Construct the LLM prompt

    prompt = build_rag_prompt(
        question,
        context
    )

    # 5. Generate a structured answer

    generated_answer = (
        generate_structured_answer(
            prompt=prompt,
            system_prompt=RAG_SYSTEM_PROMPT
        )
    )

    # 6. Validate generated citations

    try:

        generated_answer, citations, repair_count = (
            validate_or_repair(
                question=question,
                generated_answer=generated_answer,
                context=context,
                source_map=source_map
            )
        )

    except ValueError as error:

        logger.warning(
            "Citation validation failed: %s",
            error
        )

        logger.warning(
            "Generated citation IDs: %s",
            generated_answer.citations
        )

        logger.warning(
            "Available source IDs: %s",
            list(source_map.keys())
        )

        return {
            "question": question,
            "answer": (
                "The generated answer could not "
                "pass citation validation."
            ),
            "citations": [],
            "insufficient_evidence": True,
            "retrieved_chunks": len(source_map),
            "model": LLM_MODEL
        }

    # 7. Return the final grounded response

    return {
        "question": question,
        "answer": generated_answer.answer,
        "citations": citations,
        "insufficient_evidence": (
            generated_answer.insufficient_evidence
        ),
        "retrieved_chunks": len(source_map),
        "model": (
            get_used_models()[-1]
            if get_used_models()
            else LLM_MODEL
        ),

        "models_used": list(
            dict.fromkeys(get_used_models())
        ),
        "citation_repairs": repair_count,
        
    }
