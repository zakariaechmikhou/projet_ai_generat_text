"""Doublures de test : faux modèle d'embeddings et Qdrant en mémoire (aucun réseau, aucun coût)."""

import hashlib
import math
import re

from qdrant_client import QdrantClient

from app.ai.rag.embeddings import EmbeddingProvider
from app.ai.rag.vector_store import QdrantVectorStore

FAKE_DIM = 64


class FakeEmbeddingProvider(EmbeddingProvider):
    """Sac de mots haché : deux textes qui partagent des mots ont des vecteurs proches."""

    model_name = "fake-hash-embeddings"
    dim = FAKE_DIM

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.passage_calls = 0

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * self.dim
        for word in re.findall(r"\w+", text.lower()):
            v[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dim] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        if self.fail:
            raise RuntimeError("API d'embeddings indisponible (simulé)")
        self.passage_calls += 1
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


def memory_store(dim: int = FAKE_DIM, collection: str = "test_chunks") -> QdrantVectorStore:
    """Qdrant en mode local en mémoire : même API que le serveur, détruit à la fin du test."""
    return QdrantVectorStore(client=QdrantClient(":memory:"), collection=collection, dim=dim)
