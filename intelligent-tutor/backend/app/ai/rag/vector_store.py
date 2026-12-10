"""Stockage et recherche des chunks dans Qdrant (base vectorielle).

Rappel de l'architecture : PostgreSQL = données métier, Qdrant = vecteurs + texte des chunks.
Le lien entre les deux se fait par `source_path` (chemin du cours, ex. "python/04-poo.md").

Chaque point Qdrant :
- id      = id déterministe du chunk (uuid5) → réindexer remplace au lieu de dupliquer ;
- vector  = embedding du chunk ;
- payload = métadonnées (matière, chapitre, section, texte, chemin, empreinte…).
"""

from pydantic import BaseModel
from qdrant_client import QdrantClient, models

from app.ai.rag.chunker import Chunk
from app.core.config import Settings, get_settings

# Champs du payload indexés pour filtrer rapidement (recherche par matière / chapitre).
INDEXED_FIELDS = ("subject", "chapter", "source_path")


class VectorStoreError(RuntimeError):
    """Collection incompatible ou erreur Qdrant."""


class SearchResult(BaseModel):
    """Un passage retrouvé, avec son score de similarité cosinus."""

    score: float
    chunk: Chunk


def _filter(subject: str | None = None, chapter: str | None = None, source_path: str | None = None):
    conditions = [
        models.FieldCondition(key=key, match=models.MatchValue(value=value))
        for key, value in (("subject", subject), ("chapter", chapter), ("source_path", source_path))
        if value
    ]
    return models.Filter(must=conditions) if conditions else None


class QdrantVectorStore:
    def __init__(self, client: QdrantClient, collection: str, dim: int) -> None:
        self.client = client
        self.collection = collection
        self.dim = dim

    # ---------- Collection ----------

    def ensure_collection(self, recreate: bool = False) -> bool:
        """Crée la collection si besoin. Renvoie True si elle vient d'être créée.

        Si elle existe avec une autre dimension (modèle d'embeddings changé), on refuse :
        mélanger des vecteurs de modèles différents rendrait la recherche absurde.
        """
        exists = self.client.collection_exists(self.collection)
        if exists and recreate:
            self.client.delete_collection(self.collection)
            exists = False
        if exists:
            size = self.client.get_collection(self.collection).config.params.vectors.size
            if size != self.dim:
                raise VectorStoreError(
                    f"La collection '{self.collection}' contient des vecteurs de dimension {size}, "
                    f"mais EMBEDDING_DIM={self.dim}. Le modèle d'embeddings a changé : "
                    f"relancer l'indexation avec --recreate."
                )
            return False

        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=models.VectorParams(size=self.dim, distance=models.Distance.COSINE),
        )
        for field in INDEXED_FIELDS:
            self.client.create_payload_index(
                collection_name=self.collection,
                field_name=field,
                field_schema=models.PayloadSchemaType.KEYWORD,
            )
        return True

    # ---------- Écriture ----------

    def upsert_chunks(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if len(chunks) != len(vectors):
            raise VectorStoreError(f"{len(chunks)} chunks pour {len(vectors)} vecteurs")
        if not chunks:
            return
        points = [
            models.PointStruct(id=c.id, vector=v, payload=c.model_dump(exclude={"id"}))
            for c, v in zip(chunks, vectors)
        ]
        self.client.upsert(collection_name=self.collection, points=points, wait=True)

    def delete_document(self, source_path: str) -> None:
        """Supprime tous les chunks d'un cours (avant réindexation ou si le cours est retiré)."""
        self.client.delete(
            collection_name=self.collection,
            points_selector=models.FilterSelector(filter=_filter(source_path=source_path)),
            wait=True,
        )

    # ---------- Lecture ----------

    def count(self, source_path: str | None = None) -> int:
        return self.client.count(
            collection_name=self.collection,
            count_filter=_filter(source_path=source_path),
            exact=True,
        ).count

    def get_chapter_chunks(self, subject: str, chapter: str, limit: int = 200) -> list[Chunk]:
        """Tous les chunks d'un chapitre, dans l'ordre du cours (pour générer des exercices)."""
        points, _ = self.client.scroll(
            collection_name=self.collection,
            scroll_filter=_filter(subject=subject, chapter=chapter),
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )
        chunks = [Chunk(id=str(p.id), **p.payload) for p in points]
        return sorted(chunks, key=lambda c: (c.source_path, c.chunk_index))

    def search(
        self,
        vector: list[float],
        top_k: int = 5,
        subject: str | None = None,
        chapter: str | None = None,
        score_threshold: float | None = None,
    ) -> list[SearchResult]:
        """Les top_k chunks les plus proches, éventuellement filtrés par matière / chapitre."""
        response = self.client.query_points(
            collection_name=self.collection,
            query=vector,
            query_filter=_filter(subject=subject, chapter=chapter),
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
        )
        return [
            SearchResult(score=p.score, chunk=Chunk(id=str(p.id), **p.payload))
            for p in response.points
        ]


def get_vector_store(settings: Settings | None = None) -> QdrantVectorStore:
    s = settings or get_settings()
    return QdrantVectorStore(
        client=QdrantClient(url=s.qdrant_url, timeout=30),
        collection=s.qdrant_collection,
        dim=s.embedding_dim,
    )
