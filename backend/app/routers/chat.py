
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from google.genai import errors
from pydantic import ValidationError

from sqlalchemy.orm import Session

from app.database import get_db

from app.models import Document

from app.schemas import (
    ChatRequest,
    ChatResponse
)

from app.services.rag_service import (
    answer_question
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/chat",
    tags=["AI Chat"]
)


@router.post(
    "",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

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

    try:

        return answer_question(
            db=db,
            question=question,
            top_k=request.top_k,
            document_id=request.document_id
        )

    except errors.APIError as error:

        logger.warning(
            "LLM provider error: %s - %s",
            error.code,
            error.message
        )

        if error.code == 429:

            raise HTTPException(
                status_code=429,
                detail="AI provider quota exceeded"
            ) from error

        raise HTTPException(
            status_code=502,
            detail="AI provider request failed"
        ) from error

    except ValidationError as error:

        raise HTTPException(
            status_code=502,
            detail="Invalid AI response format"
        ) from error

    except Exception as error:

        logger.error(
            "RAG failure: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate answer"
        ) from error
