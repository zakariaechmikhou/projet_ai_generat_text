"""Tests du stockage Qdrant (Qdrant en mémoire, sans Docker ni réseau)."""

import pytest

from app.ai.rag.chunker import Chunk
from app.ai.rag.vector_store import VectorStoreError
from tests.test_rag.fakes import FakeEmbeddingProvider, memory_store


def make_chunk(i: int, text: str, subject: str = "python", chapter: str = "poo",
               source: str = "python/04-poo.md") -> Chunk:
    return Chunk(id=f"00000000-0000-0000-0000-{i:012d}", text=text, subject=subject, chapter=chapter,
                 chapter_title="T", section=f"S{i}", chunk_index=i, part=1, source_path=source,
                 content_hash="h")


@pytest.fixture
def filled_store():
    store, provider = memory_store(), FakeEmbeddingProvider()
    store.ensure_collection()
    chunks = [
        make_chunk(1, "classe objet héritage python", chapter="poo"),
        make_chunk(2, "liste tuple dictionnaire python", chapter="types-structures",
                   source="python/02-types-structures.md"),
        make_chunk(3, "rétropropagation gradient réseau neurones", subject="deep-learning",
                   chapter="retropropagation", source="deep-learning/02-retropropagation.md"),
    ]
    store.upsert_chunks(chunks, provider.embed_passages([c.text for c in chunks]))
    return store, provider


def test_ensure_collection_is_idempotent():
    store = memory_store()
    assert store.ensure_collection() is True     # créée
    assert store.ensure_collection() is False    # déjà là


def test_dimension_mismatch_is_refused():
    store = memory_store(dim=64)
    store.ensure_collection()
    other = type(store)(client=store.client, collection=store.collection, dim=128)
    with pytest.raises(VectorStoreError, match="--recreate"):
        other.ensure_collection()


def test_search_returns_most_similar_chunk_with_payload(filled_store):
    store, provider = filled_store
    results = store.search(provider.embed_query("gradient du réseau de neurones"), top_k=2)
    assert results[0].chunk.chapter == "retropropagation"
    assert results[0].chunk.section == "S3"          # payload complet restitué
    assert results[0].score >= results[1].score


def test_search_filters_by_subject_and_chapter(filled_store):
    store, provider = filled_store
    q = provider.embed_query("gradient réseau")
    assert {r.chunk.subject for r in store.search(q, top_k=10, subject="python")} == {"python"}
    only = store.search(q, top_k=10, subject="python", chapter="poo")
    assert [r.chunk.chapter for r in only] == ["poo"]


def test_upsert_same_id_replaces_instead_of_duplicating(filled_store):
    store, provider = filled_store
    chunk = make_chunk(1, "nouveau texte")
    store.upsert_chunks([chunk], provider.embed_passages([chunk.text]))
    assert store.count() == 3


def test_delete_document_removes_only_its_chunks(filled_store):
    store, _ = filled_store
    store.delete_document("python/04-poo.md")
    assert store.count(source_path="python/04-poo.md") == 0
    assert store.count() == 2
