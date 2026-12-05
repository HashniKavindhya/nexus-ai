
from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth_service import CurrentUser
from app.services.ownership import owned_or_404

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

        owned_or_404(db, Document, request.document_id, user.id)

    return semantic_search(
        db=db,
        question=question,
        owner_id=user.id,
        top_k=request.top_k,
        document_id=request.document_id
    )
