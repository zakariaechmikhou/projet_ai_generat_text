"""Schémas du chat et des matières."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.ai.rag.pipeline import SourceRef


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: uuid.UUID | None = None   # None → nouvelle conversation
    subject: str | None = None                 # slug de matière (filtre de recherche)
    chapter: str | None = None                 # slug de chapitre
    level: Literal["debutant", "intermediaire", "avance"] | None = None


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message_id: uuid.UUID
    answer: str
    grounded: bool
    sources: list[SourceRef]
    citations_missing: bool
    latency_s: float
    level_used: str | None = None   # niveau d'explication appliqué (choisi ou déduit de la maîtrise)
    mode: str = "grounded"          # grounded | out_of_scope | small_talk
    intent: str | None = None       # intention détectée (phase 14)
    intent_method: str | None = None  # rules | ml | default


class MessageRead(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    sources: list[dict] | None = None
    created_at: datetime


class ConversationSummary(BaseModel):
    id: uuid.UUID
    title: str
    subject_id: int | None
    created_at: datetime
    updated_at: datetime
    message_count: int


class ConversationDetail(ConversationSummary):
    messages: list[MessageRead]


class ChapterRead(BaseModel):
    id: int
    slug: str
    title: str
    position: int
    concepts: list[str]


class SubjectRead(BaseModel):
    id: int
    slug: str
    name: str
    description: str | None
    chapter_count: int


class ChapterDetail(BaseModel):
    """Contenu d'un chapitre pour la page « Détail d'un chapitre »."""

    id: int
    slug: str
    title: str
    position: int
    subject_id: int
    subject_slug: str
    subject_name: str
    level: str | None
    concepts: list[str]
    sections: list[str]
    content: str | None  # Markdown du cours (sans l'en-tête YAML) ; None si aucun cours indexé
