"""Dépendances FastAPI partagées : session, utilisateur courant, rôles, services IA.

Les services IA (Qdrant, embeddings, LLM) sont créés UNE fois (lru_cache) et injectés
par dépendance : les tests les remplacent par des doublures via app.dependency_overrides.
"""

from collections.abc import Callable
from functools import lru_cache

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.ai.llm.base import LLMProvider
from app.ai.llm.nvidia import get_llm_provider
from app.ai.rag.embeddings import EmbeddingProvider, get_embedding_provider
from app.ai.rag.vector_store import QdrantVectorStore, get_vector_store
from app.core.security import TokenError, decode_access_token
from app.database.session import get_db
from app.models import User
from app.models.enums import RoleName

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        user_id = decode_access_token(token)
    except TokenError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc),
                            headers={"WWW-Authenticate": "Bearer"}) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="compte introuvable ou désactivé",
                            headers={"WWW-Authenticate": "Bearer"})
    return user


def require_role(*roles: RoleName) -> Callable[[User], User]:
    """Dépendance : refuse (403) si l'utilisateur n'a pas l'un des rôles demandés."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role.name not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="accès réservé")
        return user

    return checker


@lru_cache
def get_store() -> QdrantVectorStore:
    return get_vector_store()


@lru_cache
def get_embedder() -> EmbeddingProvider:
    return get_embedding_provider()


@lru_cache
def get_llm() -> LLMProvider:
    return get_llm_provider()


__all__ = ["get_db", "get_current_user", "require_role", "get_store", "get_embedder", "get_llm"]
