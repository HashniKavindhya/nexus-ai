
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


def answer_question(
    db,
    question,
    top_k=RAG_TOP_K,
    document_id=None
):

    # 1. Retrieve relevant document passages

    results = semantic_search(
        db=db,
        question=question,
        top_k=top_k,
        document_id=document_id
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

        citations = validate_citations(
            generated_answer,
            source_map
        )

    except ValueError:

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
        "model": LLM_MODEL
    }
