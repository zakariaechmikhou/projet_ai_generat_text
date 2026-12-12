"""Calcul des embeddings (vecteurs) des passages de cours et des questions.

Une interface commune `EmbeddingProvider` permet de changer de fournisseur dans .env
(EMBEDDING_PROVIDER) sans toucher au reste du code. Implémentés : API NVIDIA NIM (par défaut) et modèle local sentence-transformers (phase 15).

Les modèles d'embeddings « asymétriques » encodent différemment une question (query)
et un passage (passage) : il faut toujours utiliser embed_query pour la question de
l'étudiant et embed_passages pour les chunks indexés.
"""

import logging
import time
from abc import ABC, abstractmethod

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class EmbeddingError(RuntimeError):
    """Échec du calcul d'embeddings (clé invalide, modèle indisponible, réseau…)."""


class EmbeddingProvider(ABC):
    model_name: str
    dim: int

    @abstractmethod
    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Vecteurs des passages à indexer."""

    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        """Vecteur d'une question, pour la recherche."""


class NvidiaEmbeddingProvider(EmbeddingProvider):
    """API NVIDIA NIM (compatible OpenAI) : POST {base_url}/embeddings."""

    RETRY_STATUSES = {429, 500, 502, 503, 504}

    def __init__(
        self,
        api_key: str,
        model: str,
        dim: int,
        base_url: str = "https://integrate.api.nvidia.com/v1",
        batch_size: int = 32,
        max_retries: int = 4,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key:
            raise EmbeddingError("NVIDIA_API_KEY est vide dans backend/.env")
        self.model_name = model
        self.dim = dim
        self.batch_size = batch_size
        self.max_retries = max_retries
        self._client = client or httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
        )

    def _post(self, texts: list[str], input_type: str) -> list[list[float]]:
        payload = {
            "model": self.model_name,
            "input": texts,
            "input_type": input_type,  # "query" ou "passage"
            "encoding_format": "float",
            "truncate": "END",  # tronque un texte trop long au lieu d'échouer
        }
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.post("/embeddings", json=payload)
            except httpx.TransportError as exc:
                if attempt == self.max_retries:
                    raise EmbeddingError(f"API NVIDIA injoignable : {exc}") from exc
                response = None
            if response is not None and response.status_code == 200:
                data = sorted(response.json()["data"], key=lambda d: d["index"])
                vectors = [d["embedding"] for d in data]
                if len(vectors) != len(texts):
                    raise EmbeddingError(f"{len(vectors)} vecteurs reçus pour {len(texts)} textes")
                if any(len(v) != self.dim for v in vectors):
                    raise EmbeddingError(
                        f"dimension reçue {len(vectors[0])} ≠ EMBEDDING_DIM={self.dim} "
                        f"(vérifier NVIDIA_EMBED_MODEL et EMBEDDING_DIM dans .env)"
                    )
                return vectors
            if response is not None and response.status_code not in self.RETRY_STATUSES:
                raise EmbeddingError(
                    f"API NVIDIA : HTTP {response.status_code} — {response.text[:200]}"
                )
            if attempt < self.max_retries:
                wait = 2**attempt  # 1 s, 2 s, 4 s, 8 s
                logger.warning("API NVIDIA indisponible (tentative %s), nouvel essai dans %ss", attempt + 1, wait)
                time.sleep(wait)
        raise EmbeddingError("API NVIDIA : nombre maximal de tentatives atteint")

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            vectors.extend(self._post(texts[start : start + self.batch_size], "passage"))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._post([text], "query")[0]


class LocalEmbeddingProvider(EmbeddingProvider):
    """Embeddings calculés SUR LA MACHINE avec sentence-transformers (aucune API, aucune donnée envoyée).

    Modèle par défaut : intfloat/multilingual-e5-base (Transformer XLM-R, 278 M paramètres, 768 dimensions).
    Les modèles E5 attendent les préfixes « query: » (question) et « passage: » (passage).
    Sur CPU (pas de CUDA) : ~0,2 s par passage à indexer, ~30 ms par question.
    """

    def __init__(self, model: str = "intfloat/multilingual-e5-base", dim: int | None = None,
                 batch_size: int = 16) -> None:
        from sentence_transformers import SentenceTransformer  # import tardif : bibliothèque lourde

        self.model_name = model
        self._model = SentenceTransformer(model, device="cpu")
        self.dim = dim or (getattr(self._model, "get_embedding_dimension", None) or self._model.get_sentence_embedding_dimension)()
        self.batch_size = batch_size
        self._e5 = "e5" in model.lower()

    def _encode(self, texts: list[str], prefix: str) -> list[list[float]]:
        if self._e5:
            texts = [f"{prefix}: {t}" for t in texts]
        vectors = self._model.encode(texts, batch_size=self.batch_size, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts, "passage")

    def embed_query(self, text: str) -> list[float]:
        return self._encode([text], "query")[0]


def get_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider:
    """Fabrique le fournisseur configuré dans .env."""
    s = settings or get_settings()
    if s.embedding_provider == "nvidia":
        return NvidiaEmbeddingProvider(
            api_key=s.nvidia_api_key.get_secret_value() if s.nvidia_api_key else "",
            model=s.nvidia_embed_model,
            dim=s.embedding_dim,
            base_url=s.nvidia_base_url,
        )
    if s.embedding_provider == "local":
        return LocalEmbeddingProvider(model=s.local_embed_model, dim=s.embedding_dim)
    raise EmbeddingError(f"EMBEDDING_PROVIDER inconnu : {s.embedding_provider!r}")
