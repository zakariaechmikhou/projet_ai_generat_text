"""Tests de l'indexation incrémentale (PostgreSQL de test en transaction annulée + Qdrant en mémoire).

Les cours de test sont écrits dans un dossier temporaire : le vrai corpus et la vraie
collection Qdrant ne sont jamais touchés.
"""

from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.indexer import index_corpus
from app.models import Document
from app.models.enums import DocumentStatus
from scripts.seed import seed
from tests.test_rag.fakes import FakeEmbeddingProvider, memory_store

REL = "python/99-test-indexation.md"
COURSE = """---
subject: python
chapter: introduction-python
title: Cours de test
level: debutant
concepts:
  - name: Variables
authoring: assiste-ia
reviewed: false
---

# Cours de test

## Variables
Une variable associe un nom à une valeur.

## Boucles
La boucle for parcourt une séquence.
"""


@pytest.fixture
def env(db: Session, tmp_path: Path):
    seed(db)                                   # matières et chapitres
    (tmp_path / "python").mkdir()
    course = tmp_path / REL
    course.write_text(COURSE, encoding="utf-8")
    store, provider = memory_store(), FakeEmbeddingProvider()
    return db, tmp_path, course, store, provider


def run(env, **kwargs):
    db, data_dir, _, store, provider = env
    return index_corpus(db, store, provider, data_dir=data_dir, **kwargs)


def row(db: Session) -> Document | None:
    return db.scalar(select(Document).where(Document.file_path == REL))


def test_first_run_indexes_and_records_document(env):
    db, _, _, store, _ = env
    report = run(env)
    assert report.indexed == [REL]
    assert store.count(source_path=REL) == 2
    r = row(db)
    assert r.status == DocumentStatus.INDEXED and r.chunk_count == 2 and r.indexed_at is not None


def test_second_run_skips_unchanged_course(env):
    run(env)
    provider = env[4]
    calls_after_first = provider.passage_calls
    report = run(env)
    assert report.skipped == [REL] and report.indexed == []
    assert provider.passage_calls == calls_after_first      # aucun embedding recalculé


def test_modified_course_is_reindexed_without_orphans(env):
    db, _, course, store, _ = env
    run(env)
    course.write_text(COURSE.split("## Boucles")[0], encoding="utf-8")   # une section en moins
    report = run(env)
    assert report.indexed == [REL]
    assert store.count(source_path=REL) == 1                 # l'ancien 2e chunk a disparu
    assert row(db).chunk_count == 1


def test_course_is_reindexed_if_qdrant_was_emptied(env):
    _, _, _, store, _ = env
    run(env)
    store.delete_document(REL)                               # collection vidée « par accident »
    report = run(env)
    assert report.indexed == [REL]
    assert store.count(source_path=REL) == 2


def test_force_reindexes_everything(env):
    run(env)
    assert run(env, force=True).indexed == [REL]


def test_deleted_course_is_removed_from_qdrant_and_database(env):
    db, _, course, store, _ = env
    run(env)
    course.unlink()
    report = run(env)
    assert REL in report.removed
    assert store.count(source_path=REL) == 0
    assert row(db) is None


def test_malformed_course_fails_but_keeps_previous_index(env):
    db, _, course, store, _ = env
    run(env)
    course.write_text("pas d'en-tête YAML", encoding="utf-8")
    report = run(env)
    assert report.failed and REL not in report.removed
    assert store.count(source_path=REL) == 2                 # l'ancienne version reste consultable


def test_embedding_failure_marks_document_failed_and_keeps_old_chunks(env):
    db, data_dir, course, store, _ = env
    run(env)
    course.write_text(COURSE + "\n## Ajout\nNouveau contenu.\n", encoding="utf-8")
    report = index_corpus(db, store, FakeEmbeddingProvider(fail=True), data_dir=data_dir)
    assert REL in report.failed
    assert row(db).status == DocumentStatus.FAILED
    assert store.count(source_path=REL) == 2                 # rien supprimé avant l'échec de l'API


def test_unknown_chapter_is_reported(env):
    _, data_dir, _, _, _ = env
    (data_dir / "python" / "98-inconnu.md").write_text(
        COURSE.replace("chapter: introduction-python", "chapter: chapitre-inexistant"), encoding="utf-8")
    report = run(env)
    assert any("absent de la base" in msg for msg in report.failed.values())
