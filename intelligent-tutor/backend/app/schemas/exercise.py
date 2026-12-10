"""Schémas renvoyés à l'interface (API, phase 11).

SÉPARATION STRICTE (ENF02) :
- `QuestionPublic` / `ExercisePublic` : ce que l'étudiant voit AVANT de répondre.
  Ils ne contiennent AUCUN champ de réponse (bonne réponse, barème, explication).
- `QuestionWithKey` : vue complète, réservée à l'après-soumission et aux enseignants.
"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.enums import Difficulty, QuestionType


class ChoicePublic(BaseModel):
    id: str
    text: str


class QuestionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    position: int
    question_type: QuestionType
    statement: str
    choices: list[ChoicePublic] | None = None
    max_points: float
    skill: str | None = None


class ExercisePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    difficulty: Difficulty
    exercise_type: QuestionType
    chapter_id: int
    chapter_title: str
    created_at: datetime
    total_points: float
    questions: list[QuestionPublic]


class QuestionWithKey(QuestionPublic):
    """Question + réponse de référence : seulement après soumission (ou pour un enseignant)."""

    correct_answer: dict[str, Any]
    rubric: list[dict[str, Any]] | None = None
    explanation: str
    references: list[dict[str, Any]] | None = None


class ExerciseSummary(BaseModel):
    """Ligne de la liste « Mes exercices »."""

    id: uuid.UUID
    title: str
    difficulty: Difficulty
    exercise_type: QuestionType
    chapter_title: str
    created_at: datetime
    question_count: int
    attempt_count: int
    best_percentage: float | None  # None si jamais soumis
