
from sqlalchemy import select

from app.models import (
    Document,
    DocumentPage,
    DocumentChunk
)

from app.services.embedding_service import (
    generate_query_embedding
)


def semantic_search(
    db,
    question,
    top_k=5,
    document_id=None,
    *,
    owner_id
):

    query_embedding = generate_query_embedding(
        question
    )

    # Rank only the caller's chunks before applying top-k.
    candidates = (
        select(
            DocumentChunk.id.label("chunk_id"),
            DocumentChunk.text,
            DocumentChunk.chunk_number,
            DocumentPage.page_number,
            Document.id.label("document_id"),
            Document.title,
            Document.filename,
            DocumentChunk.embedding
        )
        .join(
            DocumentPage,
            DocumentChunk.page_id == DocumentPage.id
        )
        .join(
            Document,
            DocumentPage.document_id == Document.id
        )
        .where(Document.owner_id == owner_id, Document.status == "indexed")
    )

    if document_id is not None:

        candidates = candidates.where(
            Document.id == document_id
        )

    owned_chunks = candidates.cte("owned_chunks").prefix_with("MATERIALIZED")
    distance = owned_chunks.c.embedding.cosine_distance(query_embedding)
    statement = select(
        owned_chunks.c.chunk_id,
        owned_chunks.c.text,
        owned_chunks.c.chunk_number,
        owned_chunks.c.page_number,
        owned_chunks.c.document_id,
        owned_chunks.c.title,
        owned_chunks.c.filename,
        distance.label("distance"),
    ).order_by(distance, owned_chunks.c.chunk_id).limit(top_k)

    rows = db.execute(statement).all()

    results = []

    for row in rows:

        results.append({
            "chunk_id": row.chunk_id,
            "document_id": row.document_id,
            "title": row.title,
            "filename": row.filename,
            "page_number": row.page_number,
            "chunk_number": row.chunk_number,
            "text": row.text,
            "similarity": round(
                1 - float(row.distance),
                4
            )
        })

    return results
