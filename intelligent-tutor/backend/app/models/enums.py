"""Énumérations métier partagées par les modèles (et plus tard par les schémas Pydantic)."""

from enum import Enum


class RoleName(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class DocumentStatus(str, Enum):
    PENDING = "pending"
    INDEXED = "indexed"
    FAILED = "failed"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionType(str, Enum):
    MCQ = "mcq"
    OPEN = "open"
    CODE = "code"
    CASE_STUDY = "case_study"


class GraderType(str, Enum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HUMAN = "human"


class RecommendationSource(str, Enum):
    RULES = "rules"
    ML = "ml"


class LLMFeature(str, Enum):
    """Fonctionnalité à l'origine d'un appel au LLM (suivi des coûts par usage)."""

    CHAT = "chat"
    EXERCISE_GENERATION = "exercise_generation"
    CORRECTION = "correction"
    OTHER = "other"
