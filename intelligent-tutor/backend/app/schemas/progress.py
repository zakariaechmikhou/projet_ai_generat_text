"""Schémas du suivi de progression et des recommandations."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

ChapterStatus = Literal["non_commence", "a_retravailler", "en_cours", "maitrise"]


class ConceptStat(BaseModel):
    concept: str
    answers: int
    success_rate: float  # 0..1 (moyenne des scores relatifs)


class ChapterProgress(BaseModel):
    chapter_id: int
    chapter_slug: str
    chapter_title: str
    subject_slug: str
    subject_name: str
    position: int
    status: ChapterStatus
    mastery: float | None        # 0..1 ; None si aucune réponse
    exercises_done: int
    answers: int
    correct_answers: int
    avg_score: float | None      # moyenne des pourcentages des tentatives (0..100)
    weak_concepts: list[ConceptStat]
    updated_at: datetime | None
    # Phase 14 : probabilité de réussir la prochaine question (Random Forest entraîné sur ASSISTments) ;
    # None si le modèle n'est pas disponible ou si le chapitre n'est pas commencé
    ml_success_probability: float | None = None


class SubjectProgress(BaseModel):
    subject_id: int
    subject_slug: str
    subject_name: str
    chapters_total: int
    chapters_started: int
    chapters_mastered: int
    mastery: float | None        # moyenne des maîtrises des chapitres commencés


class ScorePoint(BaseModel):
    attempt_id: uuid.UUID
    submitted_at: datetime
    percentage: float
    exercise_title: str
    chapter_title: str


class ProgressOverview(BaseModel):
    exercises_done: int
    attempts: int
    answers: int
    average_score: float | None
    chapters_started: int
    chapters_mastered: int
    subjects: list[SubjectProgress]
    timeline: list[ScorePoint]               # dernières tentatives, ordre chronologique
    to_improve: list[ChapterProgress]        # chapitres à retravailler (les plus faibles d'abord)
    mastered: list[ChapterProgress]


class RecommendationRead(BaseModel):
    id: uuid.UUID
    chapter_id: int
    chapter_slug: str
    chapter_title: str
    subject_slug: str
    concept: str | None
    reason: str
    source: str
    is_done: bool
    created_at: datetime
