"""Import de tous les modèles : nécessaire pour qu'Alembic les détecte (Base.metadata)."""

from app.database.base import Base
from app.models.attempt import Attempt, Correction, StudentAnswer
from app.models.chat import Conversation, Message
from app.models.content import Chapter, Concept, Document, Subject
from app.models.exercise import AnswerKey, Exercise, Question
from app.models.progress import Progress, Recommendation
from app.models.usage import LLMUsage
from app.models.user import Role, User

__all__ = [
    "Base",
    "Role",
    "User",
    "Subject",
    "Chapter",
    "Concept",
    "Document",
    "Conversation",
    "Message",
    "Exercise",
    "Question",
    "AnswerKey",
    "Attempt",
    "StudentAnswer",
    "Correction",
    "Progress",
    "Recommendation",
    "LLMUsage",
]
