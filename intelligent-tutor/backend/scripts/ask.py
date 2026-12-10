"""Pose une question au tuteur RAG en ligne de commande.

Usage (depuis le dossier backend, venv activé, Docker lancé, cours indexés) :
    python -m scripts.ask "Qu'est-ce que le dropout ?"
    python -m scripts.ask "C'est quoi une liste ?" --level debutant
    python -m scripts.ask "Explique l'attention" --subject nlp --level avance
    python -m scripts.ask "Recette du couscous ?"            # question hors cours
"""

import argparse

from app.ai.llm.nvidia import get_llm_provider
from app.ai.rag.embeddings import get_embedding_provider
from app.ai.rag.pipeline import RAGPipeline
from app.ai.rag.vector_store import get_vector_store


def main() -> None:
    parser = argparse.ArgumentParser(description="Poser une question au tuteur")
    parser.add_argument("question")
    parser.add_argument("--subject", help="slug de la matière (python, machine-learning, deep-learning, nlp, intelligence-artificielle)")
    parser.add_argument("--chapter", help="slug du chapitre")
    parser.add_argument("--level", choices=["debutant", "intermediaire", "avance"])
    args = parser.parse_args()

    pipeline = RAGPipeline(get_vector_store(), get_embedding_provider(), get_llm_provider())
    result = pipeline.answer(args.question, subject=args.subject, chapter=args.chapter, level=args.level)

    print(f"❓ {args.question}\n")
    print(result.answer)
    print("\n" + "─" * 70)
    if result.sources:
        print("📚 Sources citées :")
        for s in result.sources:
            print(f"  [{s.number}] {s.chapter_title} > {s.section}  ({s.source_path}, score {s.score:.3f})")
    elif result.grounded:
        print("⚠️ Réponse fondée sur les cours mais sans citation explicite.")
    if result.invalid_citations:
        print(f"🛡️ Citations inventées retirées : {result.invalid_citations}")
    t = result.timings
    print(f"ℹ️ fondée sur les cours : {'oui' if result.grounded else 'non'} | meilleur score : {result.best_score} | "
          f"{len(result.context)} extraits fournis | modèle : {result.model}")
    print(f"⏱️ embedding {t.get('embedding_s')} s · recherche {t.get('search_s')} s · LLM {t.get('llm_s')} s · "
          f"total {t.get('total_s')} s | tokens : {result.prompt_tokens} entrée, {result.completion_tokens} sortie")


if __name__ == "__main__":
    main()
