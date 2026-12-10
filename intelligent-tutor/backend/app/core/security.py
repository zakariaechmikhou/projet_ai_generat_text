"""Sécurité : hachage des mots de passe (Argon2) et jetons d'accès (JWT).

- Argon2id : algorithme recommandé pour le hachage des mots de passe (lent et coûteux en
  mémoire exprès, pour résister aux attaques par force brute). Le mot de passe en clair
  n'est jamais stocké ni journalisé.
- JWT signé (HS256) : contient l'identifiant de l'utilisateur (sub), son rôle et une date
  d'expiration. Le serveur vérifie la signature à chaque requête.
"""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings

_hasher = PasswordHasher()


class TokenError(ValueError):
    """Jeton absent, invalide ou expiré."""


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def _secret() -> str:
    key = get_settings().jwt_secret_key
    if key is None or len(key.get_secret_value()) < 32:
        raise RuntimeError("JWT_SECRET_KEY absente ou trop courte (32 caractères minimum) dans backend/.env")
    return key.get_secret_value()


def create_access_token(user_id: uuid.UUID, role: str, expires_minutes: int | None = None) -> str:
    s = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes or s.jwt_expire_minutes),
    }
    return jwt.encode(payload, _secret(), algorithm=s.jwt_algorithm)


def decode_access_token(token: str) -> uuid.UUID:
    """Renvoie l'identifiant de l'utilisateur ; lève TokenError si le jeton est invalide ou expiré."""
    try:
        payload = jwt.decode(token, _secret(), algorithms=[get_settings().jwt_algorithm])
        return uuid.UUID(payload["sub"])
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("session expirée, reconnecte-toi") from exc
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise TokenError("jeton invalide") from exc
