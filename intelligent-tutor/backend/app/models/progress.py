"""Suivi de progression et recommandations."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, CreatedAtMixin, str_enum
from app.models.enums import RecommendationSource


class Progress(Base):
    """Agrégat de performance d'un étudiant sur un chapitre (1 ligne par couple)."""

    __tablename__ = "progress"
    __table_args__ = (
        UniqueConstraint("user_id", "chapter_id"),
        CheckConstraint(
            "mastery_score IS NULL OR (mastery_score >= 0 AND mastery_score <= 1)",
            name="mastery_range",
        ),
        CheckConstraint(
            "exercises_done >= 0 AND correct_answers >= 0", name="counts_positive"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"))
    exercises_done: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    correct_answers: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    avg_score: Mapped[float] = mapped_column(Float, server_default=text("0"))
    # Probabilité de maîtrise (0..1), calculée par règles puis par le modèle ML (phase 14)
    mastery_score: Mapped[float | None] = mapped_column(Float)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Recommendation(CreatedAtMixin, Base):
    __tablename__ = "recommendations"
    __table_args__ = (Index("ix_recommendations_user_done", "user_id", "is_done"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"))
    concept_id: Mapped[int | None] = mapped_column(ForeignKey("concepts.id", ondelete="SET NULL"))
    reason: Mapped[str] = mapped_column(Text)
    source: Mapped[RecommendationSource] = mapped_column(
        str_enum(RecommendationSource, "recommendation_source")
    )
    is_done: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
