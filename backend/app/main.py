
from fastapi import (
    FastAPI,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document

from app.schemas import (
    DocumentCreate,
    DocumentResponse
)


app = FastAPI(
    title="NexusAI API",
    description="Multi-Agent Research Assistant",
    version="0.2.0"
)


class ChatRequest(BaseModel):

    question: str = Field(min_length=1)


@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "0.2.0"
    }


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "NexusAI Backend"
    }


@app.post("/api/chat")
def chat(request: ChatRequest):

    return {
        "question": request.question,
        "answer": "AI integration coming soon.",
        "status": "success"
    }


# ==================================
# CREATE DOCUMENT RECORD
# ==================================

@app.post(
    "/api/documents",
    response_model=DocumentResponse,
    status_code=201
)
def create_document(
    request: DocumentCreate,
    db: Session = Depends(get_db)
):

    document = Document(
        title=request.title,
        filename=request.filename
    )

    db.add(document)

    db.commit()

    db.refresh(document)

    return document


# ==================================
# GET ALL DOCUMENTS
# ==================================

@app.get(
    "/api/documents",
    response_model=list[DocumentResponse]
)
def get_documents(
    db: Session = Depends(get_db)
):

    statement = select(Document).order_by(
        Document.id
    )

    return db.scalars(statement).all()


# ==================================
# GET ONE DOCUMENT
# ==================================

@app.get(
    "/api/documents/{document_id}",
    response_model=DocumentResponse
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):

    document = db.get(
        Document,
        document_id
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return document


# ==================================
# DELETE DOCUMENT
# ==================================

@app.delete("/api/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):

    document = db.get(
        Document,
        document_id
    )

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    db.delete(document)

    db.commit()

    return {
        "message": "Document deleted successfully"
    }

