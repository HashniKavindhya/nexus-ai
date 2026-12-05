
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    String,
    Integer,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.database import Base

from pgvector.sqlalchemy import Vector

from app.config import EMBEDDING_DIMENSION

from sqlalchemy.dialects.postgresql import JSONB




class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    corpus_revision: Mapped[int] = mapped_column(BigInteger, server_default="0")


class UserSession(Base):
    __tablename__ = "user_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    user: Mapped[User] = relationship()


class Document(Base):
    __table_args__ = (UniqueConstraint("owner_id", "file_hash", name="uq_documents_owner_hash"),)

    __tablename__ = "documents"

    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    stored_filename: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    file_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True
    )

    file_size: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    page_count: Mapped[int] = mapped_column(
        Integer,
        server_default="0",
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    pages: Mapped[list["DocumentPage"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


class DocumentPage(Base):

    __tablename__ = "document_pages"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "page_number",
            name="uq_document_page"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey(
            "documents.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    page_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    document: Mapped["Document"] = relationship(
        back_populates="pages"
    )

    chunks: Mapped[list["DocumentChunk"]] = relationship(
    back_populates="page",
    cascade="all, delete-orphan",
    passive_deletes=True
    )


class DocumentChunk(Base):

    __tablename__ = "document_chunks"

    __table_args__ = (
        UniqueConstraint(
            "page_id",
            "chunk_number",
            name="uq_page_chunk"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    page_id: Mapped[int] = mapped_column(
        ForeignKey(
            "document_pages.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    chunk_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    word_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    embedding: Mapped[list[float]] = mapped_column(
        Vector(EMBEDDING_DIMENSION),
        nullable=False
    )

    page: Mapped["DocumentPage"] = relationship(
        back_populates="chunks"
    )


class Conversation(Base):

    __tablename__ = "conversations"

    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


class Message(Base):

    __tablename__ = "messages"
    __table_args__ = (UniqueConstraint("conversation_id", "request_id", name="uq_messages_conversation_request"),)

    request_id: Mapped[UUID | None] = mapped_column(nullable=True)

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey(
            "conversations.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    mode: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    response_data: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    cached: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    conversation: Mapped["Conversation"] = relationship(
        back_populates="messages"
    )





