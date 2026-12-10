"""Indexation incrémentale des cours : fichiers Markdown → chunks → embeddings → Qdrant.

Pour chaque cours, la table PostgreSQL `documents` mémorise l'empreinte (SHA-256) du
contenu indexé. On ne recalcule les embeddings QUE si nécessaire :

| Situation                                              | Action        |
|--------------------------------------------------------|---------------|
| Cours jamais indexé                                    | indexer       |
| Contenu modifié (empreinte différente)                 | réindexer     |
| Indexation précédente en échec                         | réindexer     |
| Points absents de Qdrant (collection vidée/recréée)    | réindexer     |
| Option force=True                                      | réindexer     |
| Rien n'a changé                                        | ignorer       |
| Cours supprimé du dossier data/                        | retirer       |

Réindexer = supprimer les anciens points du cours puis insérer les nouveaux : un cours
raccourci ne laisse donc pas de chunks orphelins dans Qdrant.
"""

import logging
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.chunker import chunk_document
from app.ai.rag.embeddings import EmbeddingProvider
from app.ai.rag.loader import DATA_DIR, CourseDocument, DocumentError, iter_document_paths, load_document
from app.ai.rag.vector_store import QdrantVectorStore
from app.models import Chapter, Document, Subject
from app.models.enums import DocumentStatus

logger = logging.getLogger(__name__)


class IndexReport(BaseModel):
    indexed: list[str] = Field(default_factory=list)   # (ré)indexés avec succès
    skipped: list[str] = Field(default_factory=list)   # inchangés
    removed: list[str] = Field(default_factory=list)   # cours supprimés de data/
    failed: dict[str, str] = Field(default_factory=dict)  # chemin → message d'erreur
    chunks_written: int = 0


def _find_chapter(db: Session, doc: CourseDocument) -> Chapter | None:
    return db.scalar(
        select(Chapter)
        .join(Subject)
        .where(Subject.slug == doc.meta.subject, Chapter.slug == doc.meta.chapter)
    )


def _needs_indexing(row: Document | None, doc: CourseDocument, store: QdrantVectorStore, force: bool) -> bool:
    if force or row is None:
        return True
    if row.status != DocumentStatus.INDEXED or row.content_hash != doc.content_hash:
        return True
    # La base dit « indexé » : on vérifie que Qdrant contient bien les chunks.
    return store.count(source_path=doc.relative_path) != row.chunk_count


def _index_one(db: Session, doc: CourseDocument, chapter: Chapter, row: Document | None,
               store: QdrantVectorStore, provider: EmbeddingProvider) -> int:
    chunks = chunk_document(doc)
    vectors = provider.embed_passages([c.text for c in chunks])  # appel API avant toute suppression
    store.delete_document(doc.relative_path)
    store.upsert_chunks(chunks, vectors)

    if row is None:
        row = Document(chapter_id=chapter.id, file_path=doc.relative_path, title=doc.meta.title,
                       content_hash=doc.content_hash)
        db.add(row)
    row.chapter_id = chapter.id
    row.title = doc.meta.title
    row.content_hash = doc.content_hash
    row.status = DocumentStatus.INDEXED
    row.chunk_count = len(chunks)
    row.error_message = None
    row.indexed_at = datetime.now(UTC)
    db.commit()
    return len(chunks)


def index_corpus(
    db: Session,
    store: QdrantVectorStore,
    provider: EmbeddingProvider,
    data_dir: Path = DATA_DIR,
    force: bool = False,
) -> IndexReport:
    report = IndexReport()
    store.ensure_collection()
    seen_paths: set[str] = set()

    for path in iter_document_paths(data_dir):
        try:
            doc = load_document(path)
        except DocumentError as exc:
            report.failed[path.name] = str(exc)
            continue

        rel = doc.relative_path
        seen_paths.add(rel)
        chapter = _find_chapter(db, doc)
        if chapter is None:
            report.failed[rel] = (
                f"chapitre {doc.meta.subject}/{doc.meta.chapter} absent de la base "
                f"(lancer python -m scripts.seed)"
            )
            continue

        row = db.scalar(select(Document).where(Document.file_path == rel))
        if not _needs_indexing(row, doc, store, force):
            report.skipped.append(rel)
            continue

        try:
            report.chunks_written += _index_one(db, doc, chapter, row, store, provider)
            report.indexed.append(rel)
            logger.info("Indexé : %s", rel)
        except Exception as exc:  # noqa: BLE001 - on enregistre l'échec et on continue
            db.rollback()
            report.failed[rel] = f"{type(exc).__name__}: {exc}"
            if row is not None:
                row.status = DocumentStatus.FAILED
                row.error_message = str(exc)[:1000]
                db.commit()

    # Cours supprimés du dossier : on retire leurs chunks et leur ligne en base.
    # (Un fichier présent mais mal formé n'est PAS retiré : on garde sa dernière version indexée.)
    for row in db.scalars(select(Document)).all():
        if row.file_path not in seen_paths and not (data_dir / row.file_path).exists():
            store.delete_document(row.file_path)
            db.delete(row)
            report.removed.append(row.file_path)
    db.commit()
    return report
