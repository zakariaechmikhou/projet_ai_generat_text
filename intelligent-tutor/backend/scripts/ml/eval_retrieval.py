"""Expérience : qualité de la recherche du RAG selon la méthode (phase 15).

Jeu de test : datasets/retrieval/test.jsonl — 40 questions écrites à la main, chacune annotée
avec la ou les sections du cours qui y répondent.

Méthodes comparées (top 20 candidats, puis classement) :
1. TF-IDF (lexical, sans Deep Learning) — référence ;
2. Embeddings NVIDIA nemotron-3.5-embed-1b (API, collection Qdrant actuelle) ;
3. Embeddings locaux intfloat/multilingual-e5-base (CPU) ;
4. NVIDIA + reranking par cross-encoder (modèles listés dans RERANKERS).

Usage (backend, venv activé, Docker lancé, cours indexés) :
    python -m scripts.ml.eval_retrieval
    python -m scripts.ml.eval_retrieval --skip-large      # sans le gros reranker bge-m3
"""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.ai.evaluation.retrieval_metrics import evaluate
from app.ai.nlp.intent_rules import normalize
from app.ai.rag.chunker import chunk_document
from app.ai.rag.embeddings import LocalEmbeddingProvider, get_embedding_provider
from app.ai.rag.loader import load_all_documents
from app.ai.rag.vector_store import get_vector_store

ROOT = Path(__file__).resolve().parents[3]
TEST_FILE = ROOT / "datasets" / "retrieval" / "test.jsonl"
OUT_DIR = ROOT / "ml_models" / "retrieval_eval"
CANDIDATES = 20
RERANKERS = {
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1": "petit (118 M), multilingue",
    "BAAI/bge-reranker-v2-m3": "grand (568 M), multilingue",
}


def key(chunk) -> str:
    return f"{chunk.source_path}#{chunk.section}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-large", action="store_true")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tests = [json.loads(line) for line in TEST_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    chunks = [c for d in load_all_documents() for c in chunk_document(d)]
    keys = {key(c) for c in chunks}
    missing = [r for t in tests for r in t["relevant"] if r not in keys]
    assert not missing, f"sections annotées introuvables : {missing}"
    questions = [t["question"] for t in tests]
    relevant = [set(t["relevant"]) for t in tests]
    print(f"{len(tests)} questions, {len(chunks)} chunks")

    rankings: dict[str, list[list[str]]] = {}
    latency: dict[str, float] = {}

    # 1) TF-IDF lexical
    t0 = time.perf_counter()
    vec = TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2), sublinear_tf=True)
    M = vec.fit_transform([c.text for c in chunks])
    sims = (vec.transform(questions) @ M.T).toarray()
    rankings["TF-IDF (lexical)"] = [[key(chunks[i]) for i in np.argsort(-s)[:CANDIDATES]] for s in sims]
    latency["TF-IDF (lexical)"] = (time.perf_counter() - t0) / len(tests)

    # 2) NVIDIA (collection Qdrant de production)
    store, nvidia = get_vector_store(), get_embedding_provider()
    t0 = time.perf_counter()
    nvidia_candidates = [store.search(nvidia.embed_query(q), top_k=CANDIDATES) for q in questions]
    latency["Embeddings NVIDIA (API)"] = (time.perf_counter() - t0) / len(tests)
    rankings["Embeddings NVIDIA (API)"] = [[key(r.chunk) for r in res] for res in nvidia_candidates]

    # 3) e5 local (calcul en mémoire)
    e5 = LocalEmbeddingProvider()
    P = np.array(e5.embed_passages([c.text for c in chunks]))
    t0 = time.perf_counter()
    Q = np.array([e5.embed_query(q) for q in questions])
    latency["Embeddings e5-base (local)"] = (time.perf_counter() - t0) / len(tests)
    rankings["Embeddings e5-base (local)"] = [[key(chunks[i]) for i in np.argsort(-(P @ q))[:CANDIDATES]] for q in Q]

    # 4) Reranking des 20 candidats NVIDIA
    from sentence_transformers import CrossEncoder

    for model_name, description in RERANKERS.items():
        if args.skip_large and "bge" in model_name:
            continue
        ce = CrossEncoder(model_name, device="cpu", max_length=512)
        t0 = time.perf_counter()
        reranked = []
        for q, res in zip(questions, nvidia_candidates):
            scores = ce.predict([(q, r.chunk.text) for r in res], batch_size=8)
            reranked.append([key(res[i].chunk) for i in np.argsort(-np.asarray(scores))])
        label = f"NVIDIA + reranker {model_name.split('/')[-1]}"
        latency[label] = (time.perf_counter() - t0) / len(tests) + latency["Embeddings NVIDIA (API)"]
        rankings[label] = reranked
        print(f"  {label} : {latency[label]:.2f} s / question")

    results = {name: evaluate(list(zip(r, relevant))) | {"latency_s": round(latency[name], 3)}
               for name, r in rankings.items()}
    per_question = {name: [{"question": q, "top3": r[:3], "relevant": sorted(rel)}
                           for q, r, rel in zip(questions, rk, relevant)] for name, rk in rankings.items()}
    (OUT_DIR / "results.json").write_text(json.dumps({
        "date": datetime.now(UTC).isoformat(timespec="seconds"), "n_questions": len(tests),
        "candidates": CANDIDATES, "results": results, "rerankers": RERANKERS, "per_question": per_question,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    cols = ["Hit@1", "Hit@3", "Hit@5", "R@5", "MRR", "nDCG@5", "latency_s"]
    print("\n| Méthode | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols))
    for name, r in results.items():
        print(f"| {name} | " + " | ".join(f"{r[c]:.3f}" for c in cols) + " |")


if __name__ == "__main__":
    main()
