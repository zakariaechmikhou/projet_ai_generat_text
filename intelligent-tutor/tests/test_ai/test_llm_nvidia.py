"""Tests du fournisseur LLM NVIDIA (API simulée) + test d'intégration RAG de bout en bout."""

import json

import httpx
import pytest

from app.ai.llm.base import ChatMessage, LLMError
from app.ai.llm.nvidia import NvidiaLLMProvider
from app.core.config import get_settings

MESSAGES = [ChatMessage(role="user", content="Bonjour")]


def fake_api(calls: list, statuses: list[int] | None = None, content: str = "Réponse"):
    seq = iter(statuses or [])

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        status = next(seq, 200)
        if status != 200:
            return httpx.Response(status, text="erreur simulée")
        return httpx.Response(200, json={
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": 12, "completion_tokens": 3},
        })

    return httpx.MockTransport(handler)


def provider(transport) -> NvidiaLLMProvider:
    return NvidiaLLMProvider(api_key="test", model="m",
                             client=httpx.Client(base_url="https://fake", transport=transport))


def test_generate_returns_content_and_usage():
    calls: list = []
    r = provider(fake_api(calls)).generate(MESSAGES, temperature=0.1, max_tokens=50)
    assert r.content == "Réponse" and r.prompt_tokens == 12 and r.completion_tokens == 3
    body = calls[0]
    assert body["chat_template_kwargs"] == {"enable_thinking": False}   # mode raisonnement coupé
    assert body["messages"] == [{"role": "user", "content": "Bonjour"}]
    assert body["temperature"] == 0.1 and body["max_tokens"] == 50


def test_empty_answer_raises():
    with pytest.raises(LLMError, match="vide"):
        provider(fake_api([], content="  ")).generate(MESSAGES)


def test_retries_then_succeeds(monkeypatch):
    monkeypatch.setattr("app.ai.llm.nvidia.time.sleep", lambda s: None)
    calls: list = []
    assert provider(fake_api(calls, statuses=[429, 502])).generate(MESSAGES).content == "Réponse"
    assert len(calls) == 3


def test_auth_error_is_not_retried():
    calls: list = []
    with pytest.raises(LLMError, match="HTTP 401"):
        provider(fake_api(calls, statuses=[401])).generate(MESSAGES)
    assert len(calls) == 1


@pytest.mark.integration
def test_real_rag_end_to_end():
    """Vraie chaîne : NVIDIA embeddings + Qdrant (Docker, cours indexés) + LLM NVIDIA."""
    if not get_settings().nvidia_api_key:
        pytest.skip("NVIDIA_API_KEY absente")
    from app.ai.llm.nvidia import get_llm_provider
    from app.ai.rag.embeddings import get_embedding_provider
    from app.ai.rag.pipeline import RAGPipeline
    from app.ai.rag.vector_store import get_vector_store

    rag = RAGPipeline(get_vector_store(), get_embedding_provider(), get_llm_provider())
    inside = rag.answer("Qu'est-ce que le dropout ?")
    assert inside.grounded and inside.sources
    assert any(s.chapter == "regularisation" for s in inside.sources)
    outside = rag.answer("Quelle est la recette du couscous ?")
    assert not outside.grounded and not outside.sources
