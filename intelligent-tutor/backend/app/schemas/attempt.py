"""Schémas de soumission et de résultat d'une tentative."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.ai.evaluation.schemas import CriterionScore
from app.models.enums import GraderType
from app.schemas.exercise import QuestionWithKey


class SubmissionAnswer(BaseModel):
    question_id: uuid.UUID
    choice_ids: list[str] | None = None      # QCM
    text: str | None = Field(default=None, max_length=10_000)  # question ouverte
    time_spent_sec: int | None = Field(default=None, ge=0, le=86_400)


class Submission(BaseModel):
    answers: list[SubmissionAnswer]
    started_at: datetime | None = None


class QuestionResult(BaseModel):
    """Résultat d'une question : APRÈS soumission, la réponse de référence est révélée."""

    question: QuestionWithKey
    answer: dict[str, Any]
    score: float
    max_points: float
    is_correct: bool
    criteria_scores: list[CriterionScore] | None = None
    errors: list[str] = Field(default_factory=list)
    feedback: str
    improvement: str | None = None
    grader: GraderType


class AttemptResult(BaseModel):
    attempt_id: uuid.UUID
    exercise_id: uuid.UUID
    exercise_title: str
    submitted_at: datetime
    total_score: float
    max_score: float
    percentage: float
    results: list[QuestionResult]
