
import re


def normalize_source_id(source_id):

    source_id = source_id.strip().upper()

    source_id = source_id.strip("[]").strip()

    if not re.fullmatch(r"S\d+", source_id):

        raise ValueError(
            f"Invalid source ID format: {source_id}"
        )

    return source_id


def extract_inline_citations(text):

    citations = set()

    # Supports:
    # [S1]
    # [S1, S2]
    # [S1; S2]
    # [S1][S2]

    groups = re.findall(
        r"\[([^\[\]]+)\]",
        text
    )

    for group in groups:

        if not re.fullmatch(
            r"\s*S\d+(?:\s*[,;]\s*S\d+)*\s*",
            group,
            flags=re.IGNORECASE
        ):
            continue

        source_ids = re.findall(
            r"S\d+",
            group,
            flags=re.IGNORECASE
        )

        for source_id in source_ids:

            citations.add(
                source_id.upper()
            )

    return citations


def validate_citations(answer, source_map):

    citations = []

    seen = set()

    # Extract citations declared by the LLM

    for raw_source_id in answer.citations:

        source_id = normalize_source_id(
            raw_source_id
        )

        if source_id not in source_map:

            raise ValueError(
                f"Unknown source ID: {source_id}"
            )

        seen.add(source_id)

    # Extract citations appearing in the answer

    inline_citations = extract_inline_citations(
        answer.answer
    )

    # Reject invented inline citations

    unknown_sources = (
        inline_citations - set(source_map.keys())
    )

    if unknown_sources:

        raise ValueError(
            f"Unknown inline citations: "
            f"{sorted(unknown_sources)}"
        )

    # Ensure both citation sets match

    if inline_citations != seen:

        raise ValueError(
            f"Citation mismatch. "
            f"Inline: {sorted(inline_citations)}, "
            f"Declared: {sorted(seen)}"
        )

    # Require citations for supported answers

    if not answer.insufficient_evidence and not seen:

        raise ValueError(
            "Answer does not contain supporting citations"
        )

    # Build citation metadata using database evidence

    for source_id in sorted(
        seen,
        key=lambda value: int(value[1:])
    ):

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

    return citations
