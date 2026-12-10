"""Tentatives, réponses des étudiants et corrections."""

import uuid
from datetime import datetime
from typing import Any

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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, str_enum
from app.models.enums import GraderType


class Attempt(Base):
    """Une tentative = un passage d'un étudiant sur un exercice (refaisable)."""

    __tablename__ = "attempts"
    __table_args__ = (
        Index("ix_attempts_user_submitted", "user_id", "submitted_at"),
        CheckConstraint("total_score IS NULL OR total_score >= 0", name="total_score_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    exercise_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    total_score: Mapped[float | None] = mapped_column(Float)
    max_score: Mapped[float | None] = mapped_column(Float)

    answers: Mapped[list["StudentAnswer"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", passive_deletes=True
    )


class StudentAnswer(Base):
    __tablename__ = "student_answers"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id"),
        CheckConstraint("time_spent_sec IS NULL OR time_spent_sec >= 0", name="time_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("attempts.id", ondelete="CASCADE"))
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    # QCM : {"choice_ids": ["A"]} ; ouverte : {"text": "..."}
    answer: Mapped[dict[str, Any]] = mapped_column(JSONB)
    time_spent_sec: Mapped[int | None] = mapped_column(Integer)

    attempt: Mapped[Attempt] = relationship(back_populates="answers")
    correction: Mapped["Correction | None"] = relationship(
        back_populates="student_answer",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Correction(CreatedAtMixin, Base):
    __tablename__ = "corrections"
    __table_args__ = (CheckConstraint("score >= 0", name="score_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    student_answer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("student_answers.id", ondelete="CASCADE"), unique=True
    )
    score: Mapped[float] = mapped_column(Float)
    # [{"criterion": "...", "awarded": 1.5, "max": 2}, ...]
    criteria_scores: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    errors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    feedback: Mapped[str] = mapped_column(Text)
    # Piste d'amélioration concrète pour l'étudiant (questions ouvertes)
    improvement: Mapped[str | None] = mapped_column(Text)
    grader: Mapped[GraderType] = mapped_column(str_enum(GraderType, "grader_type"))
    # Validation humaine : sert à mesurer la qualité de la correction LLM (phase 16)
    human_validated: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))

    student_answer: Mapped[StudentAnswer] = relationship(back_populates="correction")
