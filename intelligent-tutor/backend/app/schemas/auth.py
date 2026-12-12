"""Schémas d'authentification et de profil."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import RoleName


def check_password_strength(v: str) -> str:
    """Règle unique (inscription, réinitialisation) : 8 à 128 caractères, au moins une lettre et un chiffre."""
    if not 8 <= len(v) <= 128:
        raise ValueError("le mot de passe doit contenir entre 8 et 128 caractères")
    if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
        raise ValueError("le mot de passe doit contenir au moins une lettre et un chiffre")
    return v


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)

    @field_validator("password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        return check_password_strength(v)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return v.strip()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # secondes


class UserRead(BaseModel):
    id: uuid.UUID
    # str (et non EmailStr) : l'email est validé à l'INSCRIPTION ; revalider en sortie ferait
    # échouer l'affichage d'anciens comptes (ex. demo@tuteur.local, domaine réservé).
    email: str
    full_name: str
    role: RoleName
    locale: str
    created_at: datetime
