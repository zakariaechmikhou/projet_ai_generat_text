"""Recherche sémantique dans Qdrant, en ligne de commande.

Usage (depuis le dossier backend, venv activé, après index_documents) :
    python -m scripts.search "Comment fonctionne le dropout ?"
    python -m scripts.search "Qu'est-ce qu'une liste ?" --subject python
    python -m scripts.search "métriques" --subject machine-learning --chapter evaluation-modeles -k 3
"""

import argparse

from app.ai.rag.embeddings import get_embedding_provider
from app.ai.rag.vector_store import get_vector_store


def main() -> None:
    parser = argparse.ArgumentParser(description="Recherche sémantique dans les cours")
    parser.add_argument("question")
    parser.add_argument("--subject", help="slug de la matière (ex. python, nlp)")
    parser.add_argument("--chapter", help="slug du chapitre (ex. poo, transformers)")
    parser.add_argument("-k", type=int, default=5, help="nombre de résultats")
    parser.add_argument("--full", action="store_true", help="afficher le texte complet des passages")
    args = parser.parse_args()

    provider = get_embedding_provider()
    store = get_vector_store()
    results = store.search(provider.embed_query(args.question), top_k=args.k,
                           subject=args.subject, chapter=args.chapter)

    filters = ", ".join(f"{k}={v}" for k, v in (("matière", args.subject), ("chapitre", args.chapter)) if v)
    print(f"❓ {args.question}" + (f"   [filtre : {filters}]" if filters else ""))
    if not results:
        print("Aucun passage trouvé.")
    for rank, r in enumerate(results, start=1):
        c = r.chunk
        print(f"\n{rank}. [{r.score:.3f}] {c.subject} / {c.chapter_title} > {c.section}  ({c.source_path})")
        body = c.text.split("\n\n", 1)[-1]
        print("   " + (body if args.full else body[:220].replace("\n", " ") + "…"))


if __name__ == "__main__":
    main()
