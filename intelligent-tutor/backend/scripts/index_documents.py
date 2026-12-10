"""Indexe les cours de data/ dans Qdrant (incrémental : seuls les cours modifiés sont traités).

Usage (depuis le dossier backend, venv activé, Docker lancé) :
    python -m scripts.index_documents             # indexation incrémentale
    python -m scripts.index_documents --force     # réindexe tous les cours
    python -m scripts.index_documents --recreate  # supprime et recrée la collection (changement de modèle)
"""

import argparse
import sys
import time

from app.ai.rag.embeddings import get_embedding_provider
from app.ai.rag.indexer import index_corpus
from app.ai.rag.vector_store import get_vector_store
from app.database.session import SessionLocal


def main() -> int:
    parser = argparse.ArgumentParser(description="Indexation des cours dans Qdrant")
    parser.add_argument("--force", action="store_true", help="réindexer tous les cours")
    parser.add_argument("--recreate", action="store_true", help="recréer la collection Qdrant")
    args = parser.parse_args()

    store = get_vector_store()
    provider = get_embedding_provider()
    if args.recreate:
        store.ensure_collection(recreate=True)
        print(f"Collection '{store.collection}' recréée.")

    t0 = time.perf_counter()
    with SessionLocal() as db:
        report = index_corpus(db, store, provider, force=args.force or args.recreate)
    elapsed = time.perf_counter() - t0

    print(f"Collection : {store.collection} | modèle : {provider.model_name} ({store.dim} dim)")
    print(f"Indexés    : {len(report.indexed)} cours ({report.chunks_written} chunks)")
    print(f"Inchangés  : {len(report.skipped)} cours")
    if report.removed:
        print(f"Retirés    : {', '.join(report.removed)}")
    for path, error in report.failed.items():
        print(f"[ÉCHEC] {path} : {error}")
    print(f"Total dans Qdrant : {store.count()} chunks | durée : {elapsed:.1f} s")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
