
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class DocumentCreate(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=255
    )

    filename: str = Field(
        min_length=1,
        max_length=255
    )


class DocumentResponse(BaseModel):

    id: int
    title: str
    filename: str
    status: str
    file_size: int | None = None
    page_count: int
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class DocumentPageResponse(BaseModel):

    id: int
    document_id: int
    page_number: int
    text: str

    model_config = ConfigDict(
        from_attributes=True
    )
