
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from google.genai import errors
from app.services.execution import GenerationUnavailable

from pydantic import ValidationError

from app.database import get_db
from app.services.auth_service import CurrentUser
from app.services.ownership import owned_or_404

from app.models import Document

from app.schemas import (
    ChatRequest,
    AgentResearchResponse
)

from app.agents.workflow import (
    run_research
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/agents",
    tags=["Multi-Agent Research"]
)


@router.post(
    "/research",
    response_model=AgentResearchResponse
)
def research(
    request: ChatRequest,
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty"
        )

    if request.document_id is not None:

        document = owned_or_404(db, Document, request.document_id, user.id)

        if document.status != "indexed":

            raise HTTPException(
                status_code=409,
                detail="Document is not indexed"
            )

    try:

        return run_research(
            db=db,
            question=question,
            owner_id=user.id,
            document_id=request.document_id,
            top_k=request.top_k
        )

    except GenerationUnavailable as error:
        raise HTTPException(error.status_code, str(error)) from error

    except errors.APIError as error:

        logger.warning(
            "Agent LLM provider error: %s",
            error.code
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

    except ValidationError as error:

        raise HTTPException(
            status_code=502,
            detail="Invalid structured AI response"
        ) from error

    except Exception as error:

        db.rollback()

        logger.error(
            "Multi-agent workflow failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Research workflow failed"
        ) from error
