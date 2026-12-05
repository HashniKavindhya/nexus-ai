import logging

from app.config import RAG_TOP_K
from app.prompts.rag_prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
from app.services.citation_repair_service import validate_or_repair
from app.services.context_service import build_context
from app.services.execution import Execution
from app.services.llm_service import generate_structured_answer
from app.services.retrieval_service import semantic_search

logger = logging.getLogger(__name__)


def answer_question(db, question, top_k=RAG_TOP_K, document_id=None, *, owner_id):
    execution = Execution()
    results = semantic_search(db=db, question=question, top_k=top_k, document_id=document_id, owner_id=owner_id)
    execution.remaining()
    context, source_map = build_context(results)
    citations = []
    insufficient = True
    validation_failed = False
    if source_map:
        generated = generate_structured_answer(
            prompt=build_rag_prompt(question, context), system_prompt=RAG_SYSTEM_PROMPT,
            execution=execution,
        )
        try:
            generated, citations, _ = validate_or_repair(
                question=question, generated_answer=generated, context=context,
                source_map=source_map, execution=execution,
            )
            answer = generated.answer
            insufficient = generated.insufficient_evidence
        except ValueError:
            validation_failed = True
            logger.warning("Citation validation failed after repair")
            answer = "The generated answer could not pass citation validation."
    elif results:
        answer = "No usable evidence was found."
    else:
        answer = "No indexed document evidence was found. Upload and index a relevant document first."
    execution.remaining()
    metadata = execution.metadata()
    if validation_failed:
        metadata["answer_model"] = None
    return {
        "question": question, "answer": answer, "citations": citations,
        "insufficient_evidence": insufficient, "retrieved_chunks": len(source_map),
        "citation_repairs": sum(a["stage"] == "citation_repair" and a["outcome"] == "success"
                                for a in execution.attempts),
        "revision_count": 0,
        **metadata,
        "model": metadata["answer_model"] or metadata["configured_model"],
    }
