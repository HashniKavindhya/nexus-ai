
from fastapi import (
    APIRouter,
    Depends
)

from sqlalchemy import select, func

from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth_service import CurrentUser

from app.models import (
    Document,
    DocumentChunk,
    DocumentPage,
    Conversation,
    Message
)


router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"]
)


@router.get("/overview")
def get_overview(
    user: CurrentUser,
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

    owned_documents = select(Document.id).where(Document.owner_id == user.id)
    owned_pages = select(DocumentPage.id).where(DocumentPage.document_id.in_(owned_documents))
    owned_conversations = select(Conversation.id).where(Conversation.owner_id == user.id)
    owned_messages = Message.conversation_id.in_(owned_conversations)

    total_documents = count_rows(Document, Document.owner_id == user.id)

    indexed_documents = count_rows(
        Document,
        Document.owner_id == user.id,
        Document.status == "indexed"
    )

    total_chunks = count_rows(
        DocumentChunk, DocumentChunk.page_id.in_(owned_pages)
    )

    total_conversations = count_rows(
        Conversation, Conversation.owner_id == user.id
    )

    total_answers = count_rows(
        Message,
        owned_messages,
        Message.role == "assistant"
    )

    cached_answers = count_rows(
        Message,
        owned_messages,
        Message.role == "assistant",
        Message.cached.is_(True)
    )

    quick_answers = count_rows(
        Message,
        owned_messages,
        Message.role == "assistant",
        Message.mode == "quick"
    )

    research_answers = count_rows(
        Message,
        owned_messages,
        Message.role == "assistant",
        Message.mode == "research"
    )

    cache_hit_rate = (
        cached_answers / total_answers * 100
        if total_answers
        else 0
    )

    metadata = Message.response_data
    model = metadata["answer_model"].as_string()
    generated_filter = (owned_messages, Message.role == "assistant", Message.cached.is_(False))
    execution = db.execute(select(
        func.coalesce(func.sum(metadata["provider_attempts_this_request"].as_integer()), 0),
        func.coalesce(func.sum(metadata["fallback_count"].as_integer()), 0),
        func.avg(metadata["duration_ms"].as_integer()),
    ).where(*generated_filter)).one()
    model_counts = db.execute(
        select(model, func.count()).where(
            *generated_filter, model.is_not(None), metadata["configured_model"].as_string().is_not(None),
        ).group_by(model).order_by(func.count().desc(), model)
    ).all()

    return {
        "generation_attempts": execution[0],
        "fallback_calls": execution[1],
        "average_generation_ms": round(execution[2]) if execution[2] is not None else None,
        "answer_models": [{"model": name, "answers": count} for name, count in model_counts],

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
