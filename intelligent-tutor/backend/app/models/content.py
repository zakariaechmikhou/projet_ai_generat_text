"""Contenus pédagogiques : matières, chapitres, notions et documents."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, str_enum
from app.models.enums import DocumentStatus


class Subject(CreatedAtMixin, Base):
    """Matière (ex. Python, Machine Learning)."""

    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    locale: Mapped[str] = mapped_column(String(10), server_default="fr")

    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="subject",
        order_by="Chapter.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Subject {self.slug}>"


class Chapter(CreatedAtMixin, Base):
    __tablename__ = "chapters"
    __table_args__ = (
        UniqueConstraint("subject_id", "slug"),
        Index("ix_chapters_subject_position", "subject_id", "position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"))
    slug: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer)

    subject: Mapped[Subject] = relationship(back_populates="chapters")
    concepts: Mapped[list["Concept"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan", passive_deletes=True
    )
    documents: Mapped[list["Document"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"<Chapter {self.slug}>"


class Concept(Base):
    """Notion évaluable d'un chapitre (granularité du module 6 : maîtrise par notion)."""

    __tablename__ = "concepts"
    __table_args__ = (UniqueConstraint("chapter_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)

    chapter: Mapped[Chapter] = relationship(back_populates="concepts")


class Document(CreatedAtMixin, Base):
    """Métadonnées d'un document de cours. Les chunks/vecteurs sont dans Qdrant."""

    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("chapter_id", "file_path"),
        Index("ix_documents_chapter_hash", "chapter_id", "content_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"))
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(String(500))
    # SHA-256 du contenu : si inchangé, pas de réindexation
    content_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[DocumentStatus] = mapped_column(
        str_enum(DocumentStatus, "document_status"), server_default=DocumentStatus.PENDING.value
    )
    chunk_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    error_message: Mapped[str | None] = mapped_column(Text)
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    chapter: Mapped[Chapter] = relationship(back_populates="documents")
