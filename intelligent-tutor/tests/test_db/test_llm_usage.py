"""Tests du journal d'usage LLM et des quotas (PostgreSQL de test, transaction annulée)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.llm.base import ChatMessage, LLMError, LLMProvider, LLMResponse
from app.core.config import get_settings
from app.models import LLMUsage
from app.models.enums import LLMFeature
from app.services.llm_usage import QuotaExceededError, TrackedLLM, get_daily_usage
from tests.test_db.test_models import make_user

MSG = [ChatMessage(role="user", content="Bonjour")]


class OkLLM(LLMProvider):
    model_name = "ok-model"

    def generate(self, messages, temperature=0.2, max_tokens=800):
        return LLMResponse(content="ok", model=self.model_name, prompt_tokens=30, completion_tokens=10, latency_s=0.2)


class FailingLLM(LLMProvider):
    model_name = "ko-model"

    def generate(self, messages, temperature=0.2, max_tokens=800):
        raise LLMError("HTTP 503 simulé")


@pytest.fixture
def limits(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "llm_daily_request_limit", 3)
    monkeypatch.setattr(settings, "llm_daily_token_limit", 1000)
    return settings


def rows(db: Session, user_id) -> list[LLMUsage]:
    return db.scalars(select(LLMUsage).where(LLMUsage.user_id == user_id)).all()


def test_successful_call_is_recorded(db: Session):
    user = make_user(db)
    TrackedLLM(OkLLM(), db, LLMFeature.CHAT, user.id).generate(MSG)
    [r] = rows(db, user.id)
    assert r.success and r.feature == LLMFeature.CHAT and r.model == "ok-model"
    assert (r.prompt_tokens, r.completion_tokens) == (30, 10)


def test_failed_call_is_recorded_and_reraised(db: Session):
    user = make_user(db)
    with pytest.raises(LLMError):
        TrackedLLM(FailingLLM(), db, LLMFeature.CHAT, user.id).generate(MSG)
    [r] = rows(db, user.id)
    assert not r.success and "503" in r.error


def test_request_quota_blocks_further_calls(db: Session, limits):
    user = make_user(db)
    llm = TrackedLLM(OkLLM(), db, LLMFeature.CHAT, user.id)
    for _ in range(3):
        llm.generate(MSG)
    with pytest.raises(QuotaExceededError, match="3/3 requêtes"):
        llm.generate(MSG)
    assert len(rows(db, user.id)) == 3                     # l'appel bloqué n'atteint pas le LLM


def test_token_quota(db: Session, limits):
    user = make_user(db)
    db.add(LLMUsage(user_id=user.id, feature=LLMFeature.CHAT, model="m", prompt_tokens=990,
                    completion_tokens=20, success=True))
    db.flush()
    with pytest.raises(QuotaExceededError, match="tokens"):
        TrackedLLM(OkLLM(), db, LLMFeature.CHAT, user.id).generate(MSG)


def test_failures_and_yesterday_do_not_count(db: Session, limits):
    user = make_user(db)
    yesterday = datetime.now(UTC) - timedelta(days=1)
    db.add_all([
        LLMUsage(user_id=user.id, feature=LLMFeature.CHAT, model="m", prompt_tokens=5000, success=True,
                 created_at=yesterday),
        LLMUsage(user_id=user.id, feature=LLMFeature.CHAT, model="m", success=False),
    ])
    db.flush()
    usage = get_daily_usage(db, user.id)
    assert usage.requests == 0 and usage.tokens == 0 and not usage.exceeded


def test_quota_is_per_user(db: Session, limits):
    alice, bob = make_user(db, "alice@test.ma"), make_user(db, "bob@test.ma")
    alice_llm = TrackedLLM(OkLLM(), db, LLMFeature.CHAT, alice.id)
    for _ in range(3):
        alice_llm.generate(MSG)
    TrackedLLM(OkLLM(), db, LLMFeature.CHAT, bob.id).generate(MSG)   # Bob n'est pas bloqué


def test_calls_without_user_are_recorded_but_not_limited(db: Session, limits):
    llm = TrackedLLM(OkLLM(), db, LLMFeature.OTHER, user_id=None)
    for _ in range(5):
        llm.generate(MSG)
    assert len(db.scalars(select(LLMUsage).where(LLMUsage.feature == LLMFeature.OTHER)).all()) >= 5
