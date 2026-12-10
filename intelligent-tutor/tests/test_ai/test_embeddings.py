"""Tests du fournisseur d'embeddings NVIDIA.

- Tests unitaires : l'API est SIMULÉE (httpx.MockTransport), aucun appel réseau.
- Test d'intégration (marqueur `integration`) : appelle la vraie API, exclu par défaut.
  Lancer avec : pytest -m integration
"""

import json
import math

import httpx
import pytest

from app.ai.rag.embeddings import EmbeddingError, NvidiaEmbeddingProvider, get_embedding_provider
from app.core.config import get_settings

DIM = 4


def fake_api(calls: list, status_sequence: list[int] | None = None, dim: int = DIM):
    """Simule l'API : renvoie un vecteur [index, 0, 0, …] par texte."""
    statuses = iter(status_sequence or [])

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body)
        status = next(statuses, 200)
        if status != 200:
            return httpx.Response(status, text="erreur simulée")
        data = [{"index": i, "embedding": [float(i)] + [0.0] * (dim - 1)} for i in range(len(body["input"]))]
        return httpx.Response(200, json={"data": list(reversed(data))})  # ordre volontairement inversé

    return httpx.MockTransport(handler)


def make_provider(transport, **kwargs) -> NvidiaEmbeddingProvider:
    client = httpx.Client(base_url="https://fake", transport=transport)
    return NvidiaEmbeddingProvider(api_key="test", model="m", dim=DIM, client=client, **kwargs)


def test_passages_are_batched_and_ordered():
    calls: list = []
    provider = make_provider(fake_api(calls), batch_size=2)
    vectors = provider.embed_passages(["a", "b", "c", "d", "e"])
    assert len(calls) == 3                                   # 2 + 2 + 1
    assert all(c["input_type"] == "passage" for c in calls)
    assert [v[0] for v in vectors] == [0, 1, 0, 1, 0]        # réordonnés selon "index"


def test_query_uses_query_input_type():
    calls: list = []
    make_provider(fake_api(calls)).embed_query("question ?")
    assert calls[0]["input_type"] == "query"
    assert calls[0]["input"] == ["question ?"]


def test_retries_on_rate_limit(monkeypatch):
    monkeypatch.setattr("app.ai.rag.embeddings.time.sleep", lambda s: None)
    calls: list = []
    provider = make_provider(fake_api(calls, status_sequence=[429, 503, 200]))
    assert len(provider.embed_query("q")) == DIM
    assert len(calls) == 3


def test_client_error_is_not_retried():
    calls: list = []
    with pytest.raises(EmbeddingError, match="HTTP 401"):
        make_provider(fake_api(calls, status_sequence=[401])).embed_query("q")
    assert len(calls) == 1


def test_wrong_dimension_is_detected():
    with pytest.raises(EmbeddingError, match="dimension"):
        make_provider(fake_api([], dim=DIM + 1)).embed_query("q")


def test_missing_api_key_is_rejected():
    with pytest.raises(EmbeddingError, match="NVIDIA_API_KEY"):
        NvidiaEmbeddingProvider(api_key="", model="m", dim=DIM)


@pytest.mark.integration
def test_real_api_ranks_relevant_passage_first():
    if not get_settings().nvidia_api_key:
        pytest.skip("NVIDIA_API_KEY absente")
    provider = get_embedding_provider()
    good = "Un tuple est une séquence non modifiable, une liste est modifiable."
    bad = "La rétropropagation calcule les gradients d'un réseau de neurones."
    q = provider.embed_query("Différence entre liste et tuple en Python ?")
    g, b = provider.embed_passages([good, bad])

    def cos(u, v):
        return sum(x * y for x, y in zip(u, v)) / (math.hypot(*u) * math.hypot(*v))

    assert len(q) == provider.dim
    assert cos(q, g) > cos(q, b) + 0.2
