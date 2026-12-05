
from sqlalchemy import select, delete
from app.services.corpus import advance_corpus_revision

from app.models import (
    Document,
    DocumentPage,
    DocumentChunk
)

from app.services.chunking_service import (
    split_into_chunks
)

from app.services.embedding_service import (
    generate_embeddings
)


def index_document(db, document_id, *, owner_id):

    document = db.scalar(
        select(Document)
        .where(Document.id == document_id, Document.owner_id == owner_id)
        .with_for_update()
    )

    if document is None:
        raise ValueError("Document not found")

    pages = db.scalars(
        select(DocumentPage)
        .where(
            DocumentPage.document_id == document_id
        )
        .order_by(DocumentPage.page_number)
    ).all()

    if not pages:
        raise ValueError(
            "Document has no extracted pages"
        )

    chunk_records = []

    for page in pages:

        chunks = split_into_chunks(page.text)

        for chunk in chunks:

            chunk_records.append({
                "page_id": page.id,
                **chunk
            })

    if not chunk_records:
        raise ValueError(
            "No searchable chunks generated"
        )

    texts = [
        chunk["text"]
        for chunk in chunk_records
    ]

    embeddings = generate_embeddings(texts)

    # Remove previous embeddings before re-indexing
    page_ids = [page.id for page in pages]

    db.execute(
        delete(DocumentChunk).where(
            DocumentChunk.page_id.in_(page_ids)
        )
    )

    for chunk, embedding in zip(
        chunk_records,
        embeddings,
        strict=True
    ):

        record = DocumentChunk(
            page_id=chunk["page_id"],
            chunk_number=chunk["chunk_number"],
            text=chunk["text"],
            word_count=chunk["word_count"],
            embedding=embedding
        )

        db.add(record)

    document.status = "indexed"
    advance_corpus_revision(db, owner_id)

    db.commit()

    return {
        "document_id": document.id,
        "status": document.status,
        "pages": len(pages),
        "chunks": len(chunk_records)
    }

