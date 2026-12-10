"""Démonstration de la recherche sémantique AVANT Qdrant (phase 5).

Découpe tout le corpus, calcule les embeddings des 224 chunks avec l'API configurée,
puis, pour quelques questions d'étudiant, affiche les 3 passages les plus proches
(similarité cosinus calculée en mémoire). Permet de vérifier que les embeddings
« comprennent » les questions avant de les stocker dans Qdrant en phase 6.

Usage (depuis backend, venv activé) :
    python -m scripts.test_embeddings
    python -m scripts.test_embeddings "Ma propre question ?"
"""

import math
import sys
import time

from app.ai.rag.chunker import chunk_document
from app.ai.rag.embeddings import get_embedding_provider
from app.ai.rag.loader import load_all_documents

DEFAULT_QUESTIONS = [
    "Comment un réseau de neurones ajuste-t-il ses poids ?",          # → rétropropagation
    "Pourquoi ne faut-il pas utiliser une liste comme valeur par défaut ?",  # → Python fonctions
    "Quelle métrique utiliser quand les classes sont déséquilibrées ?",  # → évaluation / classification
    "Comment éviter que le modèle invente des sources ?",              # → RAG / éthique
]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def main() -> None:
    questions = sys.argv[1:] or DEFAULT_QUESTIONS
    provider = get_embedding_provider()
    chunks = [c for doc in load_all_documents() for c in chunk_document(doc)]

    print(f"Modèle : {provider.model_name} ({provider.dim} dimensions)")
    t0 = time.perf_counter()
    vectors = provider.embed_passages([c.text for c in chunks])
    print(f"{len(chunks)} chunks vectorisés en {time.perf_counter() - t0:.1f} s\n")

    for q in questions:
        qv = provider.embed_query(q)
        ranked = sorted(zip(chunks, vectors), key=lambda cv: -cosine(qv, cv[1]))[:3]
        print(f"❓ {q}")
        for rank, (chunk, vec) in enumerate(ranked, start=1):
            print(f"   {rank}. [{cosine(qv, vec):.3f}] {chunk.subject} / {chunk.chapter_title} > {chunk.section}")
        print()


if __name__ == "__main__":
    main()
