"""Résultat de correction d'UNE réponse (commun aux QCM et aux questions ouvertes)."""

from pydantic import BaseModel, Field

from app.models.enums import GraderType


class CriterionScore(BaseModel):
    criterion: str
    awarded: float
    max: float
    justification: str | None = None


class GradeResult(BaseModel):
    score: float = Field(ge=0)
    max_points: float = Field(gt=0)
    criteria_scores: list[CriterionScore] | None = None
    errors: list[str] = Field(default_factory=list)
    feedback: str
    improvement: str | None = None
    grader: GraderType
    is_correct: bool  # QCM : réponse exacte ; ouverte : au moins 50 % des points
    samples: int = 1  # nombre de corrections LLM agrégées (auto-cohérence)
    score_spread: float | None = None  # écart max - min entre ces corrections (mesure d'incertitude)
