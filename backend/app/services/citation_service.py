
import re


def validate_citations(answer, source_map):

    citations = []

    seen = set()

    for source_id in answer.citations:

        if source_id not in source_map:
            raise ValueError(
                "LLM returned an unknown source ID"
            )

        if source_id in seen:
            continue

        source = source_map[source_id]

        citations.append({
            "source_id": source_id,
            "chunk_id": source["chunk_id"],
            "document_id": source["document_id"],
            "title": source["title"],
            "filename": source["filename"],
            "page_number": source["page_number"],
            "text": source["text"],
            "similarity": source["similarity"]
        })

        seen.add(source_id)

    inline_citations = set(
        re.findall(r"\[(S\d+)\]", answer.answer)
    )

    if inline_citations != seen:
        raise ValueError(
            "Inline citations do not match citation list"
        )

    if (
        not answer.insufficient_evidence
        and not citations
    ):
        raise ValueError(
            "Answer does not contain supporting citations"
        )

    return citations
