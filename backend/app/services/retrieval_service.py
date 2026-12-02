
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
    document_id=None
):

    query_embedding = generate_query_embedding(
        question
    )

    distance = (
        DocumentChunk.embedding.cosine_distance(
            query_embedding
        )
    )

    statement = (
        select(
            DocumentChunk.id.label("chunk_id"),
            DocumentChunk.text,
            DocumentChunk.chunk_number,
            DocumentPage.page_number,
            Document.id.label("document_id"),
            Document.title,
            Document.filename,
            distance.label("distance")
        )
        .join(
            DocumentPage,
            DocumentChunk.page_id == DocumentPage.id
        )
        .join(
            Document,
            DocumentPage.document_id == Document.id
        )
        .where(Document.status == "indexed")
        .order_by(distance)
        .limit(top_k)
    )

    if document_id is not None:

        statement = statement.where(
            Document.id == document_id
        )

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
