
from fastapi import (
    APIRouter,
    Depends
)

from sqlalchemy import select, func

from sqlalchemy.orm import Session

from app.database import get_db

from app.models import (
    Document,
    DocumentChunk,
    Conversation,
    Message
)


router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"]
)


@router.get("/overview")
def get_overview(
    db: Session = Depends(get_db)
):

    def count_rows(model, *conditions):

        statement = select(
            func.count()
        ).select_from(model)

        if conditions:

            statement = statement.where(
                *conditions
            )

        return db.scalar(statement) or 0

    total_documents = count_rows(
        Document
    )

    indexed_documents = count_rows(
        Document,
        Document.status == "indexed"
    )

    total_chunks = count_rows(
        DocumentChunk
    )

    total_conversations = count_rows(
        Conversation
    )

    total_answers = count_rows(
        Message,
        Message.role == "assistant"
    )

    cached_answers = count_rows(
        Message,
        Message.role == "assistant",
        Message.cached.is_(True)
    )

    quick_answers = count_rows(
        Message,
        Message.role == "assistant",
        Message.mode == "quick"
    )

    research_answers = count_rows(
        Message,
        Message.role == "assistant",
        Message.mode == "research"
    )

    cache_hit_rate = (
        cached_answers / total_answers * 100
        if total_answers
        else 0
    )

    return {

        "total_documents": total_documents,

        "indexed_documents": indexed_documents,

        "total_chunks": total_chunks,

        "total_conversations": total_conversations,

        "total_answers": total_answers,

        "cached_answers": cached_answers,

        "quick_answers": quick_answers,

        "research_answers": research_answers,

        "cache_hit_rate": round(
            cache_hit_rate,
            2
        )
    }
