
from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from app.database import get_db

from app.models import Document

from app.schemas import (
    SearchRequest,
    SearchResult
)

from app.services.retrieval_service import (
    semantic_search
)


router = APIRouter(
    prefix="/api/search",
    tags=["Semantic Search"]
)


@router.post(
    "",
    response_model=list[SearchResult]
)
def search_documents(
    request: SearchRequest,
    db: Session = Depends(get_db)
):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty"
        )

    if request.document_id is not None:

        if db.get(
            Document,
            request.document_id
        ) is None:

            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

    return semantic_search(
        db=db,
        question=question,
        top_k=request.top_k,
        document_id=request.document_id
    )
