
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form
)

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.services.auth_service import CurrentUser
from app.services.ownership import owned_or_404
from app.services.corpus import advance_corpus_revision
from app.models import Document, DocumentPage
from app.config import MAX_FILE_SIZE

from app.schemas import (
    DocumentCreate,
    DocumentResponse,
    DocumentPageResponse
)

from app.services.document_service import (
    validate_file,
    generate_file_hash,
    save_file,
    extract_pdf_pages,
    remove_file
)

from app.services.indexing_service import (
    index_document
)


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)


# Upload a real PDF
@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=201
)
def upload_document(
    user: CurrentUser,
    file: UploadFile = File(...),
    title: str = Form(...),
    db: Session = Depends(get_db)
):

    title = title.strip()

    if not title or len(title) > 255:
        raise HTTPException(
            status_code=422,
            detail="Invalid document title"
        )

    filename = file.filename or ""

    if len(filename) > 255:
        raise HTTPException(
            status_code=422,
            detail="Filename is too long"
        )

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds maximum size"
        )

    try:

        validate_file(filename, content)

        file_hash = generate_file_hash(content)

        existing = db.scalar(
            select(Document).where(
                Document.file_hash == file_hash,
                Document.owner_id == user.id
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Document already uploaded"
            )

        pages = extract_pdf_pages(content)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    stored_filename = save_file(content)

    try:

        document = Document(
            owner_id=user.id,
            title=title,
            filename=filename,
            stored_filename=stored_filename,
            file_hash=file_hash,
            file_size=len(content),
            page_count=len(pages),
            status="processed"
        )

        document.pages = [
            DocumentPage(
                page_number=page["page_number"],
                text=page["text"]
            )
            for page in pages
        ]

        db.add(document)
        db.commit()

    except IntegrityError as error:

        db.rollback()
        remove_file(stored_filename)

        raise HTTPException(
            status_code=409,
            detail="Document conflicts with an existing record"
        ) from error

    except Exception:

        db.rollback()
        remove_file(stored_filename)
        raise

    db.refresh(document)

    return document


# Create a metadata-only record
@router.post(
    "",
    response_model=DocumentResponse,
    status_code=201
)
def create_document(
    request: DocumentCreate,
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    document = Document(
        owner_id=user.id,
        title=request.title,
        filename=request.filename
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


# List documents
@router.get(
    "",
    response_model=list[DocumentResponse]
)
def get_documents(
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    return db.scalars(
        select(Document).where(Document.owner_id == user.id).order_by(Document.id)
    ).all()


# Get one document
@router.get(
    "/{document_id}",
    response_model=DocumentResponse
)
def get_document(
    document_id: int,
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    document = owned_or_404(db, Document, document_id, user.id)

    return document


# Retrieve extracted pages
@router.get(
    "/{document_id}/pages",
    response_model=list[DocumentPageResponse]
)
def get_document_pages(
    document_id: int,
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    owned_or_404(db, Document, document_id, user.id)

    return db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()


# Delete document and related pages
@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    document = owned_or_404(db, Document, document_id, user.id)

    stored_filename = document.stored_filename

    db.delete(document)
    db.flush()
    advance_corpus_revision(db, user.id)
    db.commit()

    remove_file(stored_filename)

    return {
        "message": "Document deleted successfully"
    }

@router.post("/{document_id}/index")
def index_uploaded_document(
    document_id: int,
    user: CurrentUser,
    db: Session = Depends(get_db)
):

    owned_or_404(db, Document, document_id, user.id)

    try:

        return index_document(
            db,
            document_id,
            owner_id=user.id
        )

    except ValueError as error:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception:

        db.rollback()
        raise
