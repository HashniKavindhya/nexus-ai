
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from google.genai import errors

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db

from app.models import (
    Conversation,
    Message,
    Document
)

from app.schemas import (
    ConversationCreate,
    ConversationResponse,
    MessageResponse,
    ConversationChatRequest
)

from app.services.rag_service import (
    answer_question
)

from app.agents.workflow import (
    run_research
)

from app.services.conversation_service import (
    get_recent_messages,
    build_contextual_question,
    save_conversation_exchange
)

from app.services.cache_service import (
    build_cache_key,
    get_cached_response,
    cache_response
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/conversations",
    tags=["Conversations"]
)


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=201
)
def create_conversation(
    request: ConversationCreate,
    db: Session = Depends(get_db)
):

    title = request.title.strip()

    if not title:

        raise HTTPException(
            status_code=422,
            detail="Title cannot be empty"
        )

    conversation = Conversation(
        title=title
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


@router.get(
    "",
    response_model=list[ConversationResponse]
)
def list_conversations(
    db: Session = Depends(get_db)
):

    return db.scalars(
        select(Conversation).order_by(
            Conversation.id.desc()
        )
    ).all()


@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageResponse]
)
def list_messages(
    conversation_id: int,
    db: Session = Depends(get_db)
):

    if db.get(
        Conversation,
        conversation_id
    ) is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return db.scalars(
        select(Message)
        .where(
            Message.conversation_id
            == conversation_id
        )
        .order_by(Message.id)
    ).all()


@router.post(
    "/{conversation_id}/chat",
    response_model=MessageResponse
)
def conversation_chat(
    conversation_id: int,
    request: ConversationChatRequest,
    db: Session = Depends(get_db)
):

    if db.get(
        Conversation,
        conversation_id
    ) is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty"
        )

    if request.document_id is not None:

        document = db.get(
            Document,
            request.document_id
        )

        if document is None:

            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        if document.status != "indexed":

            raise HTTPException(
                status_code=409,
                detail="Document is not indexed"
            )

    history = get_recent_messages(
        db,
        conversation_id
    )

    contextual_question = (
        build_contextual_question(
            question,
            history
        )
    )

    key = build_cache_key(
        db=db,
        question=contextual_question,
        mode=request.mode,
        document_id=request.document_id,
        top_k=request.top_k
    )

    result = get_cached_response(key)

    cache_hit = result is not None

    try:

        if result is None:

            if request.mode == "quick":

                result = answer_question(
                    db=db,
                    question=contextual_question,
                    document_id=request.document_id,
                    top_k=request.top_k
                )

            else:

                result = run_research(
                    db=db,
                    question=contextual_question,
                    document_id=request.document_id,
                    top_k=request.top_k
                )

            result["question"] = question

            cache_response(
                key,
                result
            )

        return save_conversation_exchange(
            db=db,
            conversation_id=conversation_id,
            question=question,
            response=result,
            mode=request.mode,
            cached=cache_hit
        )

    except errors.APIError as error:

        db.rollback()

        logger.warning(
            "Conversation LLM error: %s - %s",
            error.code,
            error.message
        )

        if error.code == 429:

            raise HTTPException(
                status_code=429,
                detail="AI provider quota exceeded"
            ) from error

        if error.code == 503:

            raise HTTPException(
                status_code=503,
                detail="AI model temporarily unavailable"
            ) from error

        raise HTTPException(
            status_code=502,
            detail="AI provider request failed"
        ) from error

    except Exception as error:

        db.rollback()

        logger.error(
            "Conversation workflow failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process conversation"
        ) from error


@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):

    conversation = db.get(
        Conversation,
        conversation_id
    )

    if conversation is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    db.delete(conversation)
    db.commit()

    return {
        "message": "Conversation deleted"
    }
