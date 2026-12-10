"""Exercices, questions et réponses de référence.

SÉCURITÉ PÉDAGOGIQUE (ENF02) : les réponses de référence sont dans une table séparée
(answer_keys) et la relation Question.answer_key est en lazy="raise" : y accéder sans
la charger explicitement lève une erreur. Impossible donc de l'envoyer par accident
à l'étudiant en sérialisant une question.
"""

import uuid
from typing import Any

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, CreatedAtMixin, str_enum
from app.models.enums import Difficulty, QuestionType


class Exercise(CreatedAtMixin, Base):
    __tablename__ = "exercises"
    __table_args__ = (Index("ix_exercises_creator_created", "created_by", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # RESTRICT : on ne supprime pas un chapitre qui a un historique d'exercices
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(200))
    difficulty: Mapped[Difficulty] = mapped_column(str_enum(Difficulty, "difficulty"))
    exercise_type: Mapped[QuestionType] = mapped_column(str_enum(QuestionType, "exercise_type"))
    # Traçabilité : quel LLM a généré l'exercice (utile pour l'évaluation)
    llm_model: Mapped[str | None] = mapped_column(String(150))

    questions: Mapped[list["Question"]] = relationship(
        back_populates="exercise",
        order_by="Question.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("exercise_id", "position"),
        CheckConstraint("max_points > 0", name="max_points_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    exercise_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"))
    concept_id: Mapped[int | None] = mapped_column(ForeignKey("concepts.id", ondelete="SET NULL"))
    position: Mapped[int] = mapped_column(Integer)
    question_type: Mapped[QuestionType] = mapped_column(str_enum(QuestionType, "question_type"))
    statement: Mapped[str] = mapped_column(Text)
    # QCM : [{"id": "A", "text": "..."}, ...] — visible par l'étudiant
    choices: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    max_points: Mapped[float] = mapped_column(Float)
    skill: Mapped[str | None] = mapped_column(String(150))

    exercise: Mapped[Exercise] = relationship(back_populates="questions")
    answer_key: Mapped["AnswerKey"] = relationship(
        back_populates="question",
        uselist=False,
        lazy="raise",  # doit être chargé explicitement (selectinload) côté correction
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class AnswerKey(Base):
    """Réponse de référence + barème. JAMAIS renvoyée à l'étudiant avant soumission."""

    __tablename__ = "answer_keys"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), unique=True
    )
    # QCM : {"choice_ids": ["B"]} ; ouverte : {"text": "..."}
    correct_answer: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # Barème : [{"criterion": "...", "points": 2, "description": "..."}, ...]
    rubric: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    explanation: Mapped[str] = mapped_column(Text)
    references: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)

    question: Mapped[Question] = relationship(back_populates="answer_key")
