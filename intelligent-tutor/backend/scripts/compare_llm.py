"""Banc d'essai : compare plusieurs LLM sur les mêmes tâches du tuteur.

Mesures par modèle :
- RAG : temps, tokens, taux de réponses avec citations, citations inventées retirées ;
- JSON : taux de JSON valide du premier coup, nombre moyen d'essais, échecs définitifs.
Chaque appel est enregistré dans la table llm_usage (feature = other).

Usage (backend, venv activé, Docker lancé, cours indexés) :
    python -m scripts.compare_llm
    python -m scripts.compare_llm --models nvidia/nemotron-3.5-lightning-30b-a3b nvidia/nemotron-3.5-bolt-e4b --json-runs 5
"""

import argparse
import statistics as st

from pydantic import BaseModel, Field

from app.ai.llm.base import ChatMessage
from app.ai.llm.nvidia import NvidiaLLMProvider
from app.ai.llm.structured import StructuredOutputError, generate_structured
from app.ai.rag.embeddings import get_embedding_provider
from app.ai.rag.pipeline import RAGPipeline
from app.ai.rag.vector_store import get_vector_store
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.enums import LLMFeature
from app.services.llm_usage import TrackedLLM

DEFAULT_MODELS = ["nvidia/nemotron-3.5-lightning-30b-a3b", "nvidia/nemotron-3.5-bolt-e4b"]

RAG_QUESTIONS = [
    "Qu'est-ce que le dropout ?",
    "Quelle est la différence entre une liste et un tuple ?",
    "À quoi sert la fonction softmax ?",
    "Comment fonctionne l'algorithme A* ?",
    "Pourquoi utiliser TF-IDF plutôt qu'un simple sac de mots ?",
    "Qu'est-ce que la validation croisée ?",
]

JSON_TOPICS = ["les listes Python", "la régression logistique", "le mécanisme d'attention",
               "le K-means", "les exceptions en Python", "le dropout"]


class BenchChoice(BaseModel):
    id: str = Field(pattern=r"^[A-D]$")
    text: str = Field(min_length=1)


class BenchMCQ(BaseModel):
    """Schéma de test (le vrai schéma des exercices sera défini en phase 9)."""

    statement: str = Field(min_length=10)
    choices: list[BenchChoice] = Field(min_length=4, max_length=4)
    correct_choice: str = Field(pattern=r"^[A-D]$")
    explanation: str = Field(min_length=10)


def bench_model(model: str, json_runs: int) -> dict:
    s = get_settings()
    raw = NvidiaLLMProvider(api_key=s.nvidia_api_key.get_secret_value(), model=model, base_url=s.nvidia_base_url)
    with SessionLocal() as db:
        llm = TrackedLLM(raw, db, LLMFeature.OTHER)
        rag = RAGPipeline(get_vector_store(), get_embedding_provider(), llm)

        rag_lat, rag_tokens, cited, invalid = [], [], 0, 0
        for q in RAG_QUESTIONS:
            r = rag.answer(q)
            rag_lat.append(r.timings["llm_s"])
            rag_tokens.append(r.completion_tokens or 0)
            cited += bool(r.sources)
            invalid += len(r.invalid_citations)
            print(f"  RAG  {r.timings['llm_s']:5.1f}s  sources={len(r.sources)}  {q}")

        json_attempts, json_lat, failures = [], [], 0
        for topic in JSON_TOPICS[:json_runs]:
            msgs = [ChatMessage(role="system", content="Tu es un enseignant qui rédige des QCM en français."),
                    ChatMessage(role="user", content=f"Rédige un QCM de niveau moyen sur {topic}, avec 4 choix A à D.")]
            try:
                res = generate_structured(llm, msgs, BenchMCQ)
                json_attempts.append(res.attempts)
                json_lat.append(res.latency_s)
                print(f"  JSON {res.latency_s:5.1f}s  essais={res.attempts}  {topic}")
            except StructuredOutputError as exc:
                failures += 1
                print(f"  JSON  ÉCHEC après 3 essais  {topic}")
                print(f"        dernière erreur : {exc.last_error[:200]}")

    return {
        "model": model,
        "rag_latency_median": st.median(rag_lat),
        "rag_latency_max": max(rag_lat),
        "rag_output_tokens_mean": st.mean(rag_tokens),
        "rag_cited_rate": cited / len(RAG_QUESTIONS),
        "rag_invalid_citations": invalid,
        "json_first_try_rate": sum(a == 1 for a in json_attempts) / json_runs,
        "json_attempts_mean": st.mean(json_attempts) if json_attempts else None,
        "json_latency_median": st.median(json_lat) if json_lat else None,
        "json_failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--json-runs", type=int, default=5)
    args = parser.parse_args()

    results = []
    for model in args.models:
        print(f"\n=== {model}")
        results.append(bench_model(model, args.json_runs))

    print("\n| Mesure | " + " | ".join(r["model"].split("/")[-1] for r in results) + " |")
    print("|---|" + "---|" * len(results))
    rows = [
        ("RAG : temps LLM médian (s)", "rag_latency_median", "{:.1f}"),
        ("RAG : temps LLM max (s)", "rag_latency_max", "{:.1f}"),
        ("RAG : tokens générés (moyenne)", "rag_output_tokens_mean", "{:.0f}"),
        ("RAG : réponses avec citations", "rag_cited_rate", "{:.0%}"),
        ("RAG : citations inventées retirées", "rag_invalid_citations", "{}"),
        ("JSON : valide du 1er coup", "json_first_try_rate", "{:.0%}"),
        ("JSON : essais moyens", "json_attempts_mean", "{:.2f}"),
        ("JSON : temps médian (s)", "json_latency_median", "{:.1f}"),
        ("JSON : échecs définitifs", "json_failures", "{}"),
    ]
    for label, key, fmt in rows:
        print(f"| {label} | " + " | ".join("—" if r[key] is None else fmt.format(r[key]) for r in results) + " |")


if __name__ == "__main__":
    main()
