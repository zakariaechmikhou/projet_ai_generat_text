"""Suivi des appels au LLM et quotas par utilisateur (ENF05 : contrôle des coûts).

`TrackedLLM` enveloppe n'importe quel LLMProvider (patron « décorateur ») :
1. AVANT l'appel : vérifie le quota du jour de l'utilisateur → QuotaExceededError ;
2. appelle le vrai LLM ;
3. APRÈS l'appel (succès ou échec) : enregistre une ligne dans `llm_usage`.

Le pipeline RAG, les exercices et la correction n'ont rien à changer : on leur passe
simplement un TrackedLLM au lieu du LLM brut.
"""

import uuid
from datetime import UTC, datetime, time

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.llm.base import ChatMessage, LLMError, LLMProvider, LLMResponse
from app.core.config import get_settings
from app.models import LLMUsage
from app.models.enums import LLMFeature


class QuotaExceededError(LLMError):
    """L'utilisateur a atteint sa limite quotidienne d'appels ou de tokens."""


class DailyUsage(BaseModel):
    requests: int
    tokens: int
    request_limit: int
    token_limit: int

    @property
    def exceeded(self) -> bool:
        return self.requests >= self.request_limit or self.tokens >= self.token_limit


def _start_of_day(now: datetime | None = None) -> datetime:
    now = now or datetime.now(UTC)
    return datetime.combine(now.date(), time.min, tzinfo=UTC)


def get_daily_usage(db: Session, user_id: uuid.UUID, now: datetime | None = None) -> DailyUsage:
    """Consommation du jour (UTC) : seuls les appels réussis comptent."""
    s = get_settings()
    requests, tokens = db.execute(
        select(
            func.count(LLMUsage.id),
            func.coalesce(func.sum(LLMUsage.prompt_tokens + LLMUsage.completion_tokens), 0),
        ).where(
            LLMUsage.user_id == user_id,
            LLMUsage.success.is_(True),
            LLMUsage.created_at >= _start_of_day(now),
        )
    ).one()
    return DailyUsage(requests=requests, tokens=int(tokens),
                      request_limit=s.llm_daily_request_limit, token_limit=s.llm_daily_token_limit)


class TrackedLLM(LLMProvider):
    def __init__(self, inner: LLMProvider, db: Session, feature: LLMFeature,
                 user_id: uuid.UUID | None = None) -> None:
        self.inner, self.db, self.feature, self.user_id = inner, db, feature, user_id
        self.model_name = inner.model_name

    def _record(self, success: bool, response: LLMResponse | None = None, error: str | None = None) -> None:
        self.db.add(LLMUsage(
            user_id=self.user_id,
            feature=self.feature,
            model=self.model_name,
            prompt_tokens=(response.prompt_tokens or 0) if response else 0,
            completion_tokens=(response.completion_tokens or 0) if response else 0,
            latency_s=response.latency_s if response else None,
            success=success,
            error=error[:1000] if error else None,
        ))
        self.db.commit()

    def generate(self, messages: list[ChatMessage], temperature: float = 0.2,
                 max_tokens: int = 800) -> LLMResponse:
        if self.user_id is not None:
            usage = get_daily_usage(self.db, self.user_id)
            if usage.exceeded:
                raise QuotaExceededError(
                    f"Limite quotidienne atteinte ({usage.requests}/{usage.request_limit} requêtes, "
                    f"{usage.tokens}/{usage.token_limit} tokens). Réessaie demain."
                )
        try:
            response = self.inner.generate(messages, temperature=temperature, max_tokens=max_tokens)
        except LLMError as exc:
            self._record(success=False, error=str(exc))
            raise
        self._record(success=True, response=response)
        return response
