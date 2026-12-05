
from datetime import datetime
from uuid import UUID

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

class SearchRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20
    )

    document_id: int | None = Field(
        default=None,
        gt=0
    )


class SearchResult(BaseModel):

    chunk_id: int
    document_id: int
    title: str
    filename: str
    page_number: int
    chunk_number: int
    text: str
    similarity: float


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    document_id: int | None = Field(
        default=None,
        gt=0
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10
    )


class LLMAnswer(BaseModel):

    answer: str

    citations: list[str]

    insufficient_evidence: bool


class CitationResponse(BaseModel):

    source_id: str
    chunk_id: int
    document_id: int
    title: str
    filename: str
    page_number: int
    text: str
    similarity: float


class ChatResponse(BaseModel):

    question: str
    answer: str
    citations: list[CitationResponse]
    insufficient_evidence: bool
    retrieved_chunks: int
    model: str
    answer_model: str | None = None
    configured_model: str | None = None
    models_attempted: list[str] = Field(default_factory=list)
    generation_attempts: int = 0
    successful_calls: int = 0
    fallback_count: int = 0
    duration_ms: int = 0
    generation_stages: list[dict] = Field(default_factory=list)
    citation_repairs: int = 0
    models_used: list[str] = Field(
    default_factory=list
    )



class ResearchPlan(BaseModel):

    objective: str

    tasks: list[str]

    requires_analysis: bool


class VerificationResult(BaseModel):

    approved: bool

    issues: list[str]

    feedback: str


class AgentActivity(BaseModel):

    agent: str

    status: str

    message: str


class AgentResearchResponse(ChatResponse):

    objective: str

    research_tasks: list[str]

    verification_status: str

    revision_count: int

    llm_calls: int

    agent_activity: list[AgentActivity]



class ConversationCreate(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=255
    )


class ConversationResponse(BaseModel):

    id: int
    title: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class MessageResponse(BaseModel):

    id: int
    conversation_id: int
    role: str
    content: str
    mode: str | None
    response_data: dict | None
    cached: bool
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class ResearchStreamRequest(ChatRequest):
    request_id: UUID


class ConversationChatRequest(ChatRequest):

    mode: str = Field(
        default="quick",
        pattern="^(quick|research)$"
    )

