
from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.responses import Response

from sqlalchemy.orm import Session

from app.database import get_db

from app.models import (
    Conversation,
    Message
)

from app.services.report_service import (
    generate_research_report
)


router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"]
)


@router.get(
    "/messages/{message_id}/pdf",
    response_class=Response,
    responses={
        200: {
            "content": {
                "application/pdf": {}
            }
        }
    }
)
def download_report(
    message_id: int,
    db: Session = Depends(get_db)
):

    message = db.get(
        Message,
        message_id
    )

    if message is None:

        raise HTTPException(
            status_code=404,
            detail="Message not found"
        )

    if (
        message.role != "assistant"
        or not message.response_data
    ):

        raise HTTPException(
            status_code=400,
            detail="Message has no research report"
        )

    conversation = db.get(
        Conversation,
        message.conversation_id
    )

    if conversation is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    pdf_data = generate_research_report(
        conversation,
        message
    )

    filename = (
        f"nexusai-report-{message_id}.pdf"
    )

    return Response(
        content=pdf_data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
            "Cache-Control": "no-store"
        }
    )
