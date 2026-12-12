"""Schémas de l'administration : gestion des comptes et suivi des étudiants."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import RoleName
from app.schemas.auth import check_password_strength
from app.schemas.progress import ChapterProgress, ProgressOverview


def _strip_name(v: str | None) -> str | None:
    if v is None:
        return v
    v = v.strip()
    if len(v) < 2:
        raise ValueError("le nom doit contenir au moins 2 caractères")
    return v


class AdminUserRead(BaseModel):
    """Compte vu par l'administrateur (jamais le mot de passe ni son empreinte)."""

    id: uuid.UUID
    email: str
    full_name: str
    role: RoleName
    is_active: bool
    created_at: datetime
    # Activité (étudiants) : None si aucune tentative
    attempts: int = 0
    average_score: float | None = None   # moyenne des pourcentages (0..100)
    last_activity: datetime | None = None


class UserCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(max_length=150)
    password: str = Field(max_length=128)
    role: RoleName = RoleName.STUDENT

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return _strip_name(v)

    @field_validator("password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        return check_password_strength(v)


class UserUpdateRequest(BaseModel):
    """Champs modifiables ; un champ absent n'est pas modifié."""

    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=150)
    role: RoleName | None = None
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        return _strip_name(v)


class PasswordResetRequest(BaseModel):
    new_password: str = Field(max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        return check_password_strength(v)


class StudentDetail(BaseModel):
    """Fiche de suivi d'un étudiant : compte, vue d'ensemble, progression par chapitre."""

    student: AdminUserRead
    overview: ProgressOverview
    chapters: list[ChapterProgress]
