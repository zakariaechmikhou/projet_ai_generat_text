"""Évaluation des RÉPONSES du tuteur RAG de bout en bout (phase 16.4).

Contrairement à eval_retrieval.py (qui ne mesure que la recherche), on appelle ici le vrai
pipeline du chat : intention → recherche → LLM → contrôle des citations.

Jeux de test (écrits à la main, indépendants de l'entraînement) :
- datasets/retrieval/test.jsonl : 40 questions DU cours, avec les sections pertinentes ;
- datasets/rag/out_of_scope.jsonl : 20 messages HORS cours (15 hors sujet, 5 bavardage).

Mesures automatiques :
- détection du périmètre : question du cours → mode « grounded » ; hors sujet → « out_of_scope » ;
  bavardage → « small_talk » (matrice de confusion des modes) ;
- citations : part des réponses fondées citant au moins une source ; citations inventées retirées ;
- exactitude des sources : part des sources citées qui sont des sections annotées pertinentes,
  et part des réponses citant au moins une section pertinente ;
- hors cours : refus imposé par le code pour les sujets hors informatique (champ « domain ») ;
- coût et latence (tokens, secondes).
La FIDÉLITÉ (la réponse dit-elle seulement ce que disent les sources ?) n'est PAS jugée par un LLM
(il se jugerait lui-même) : un fichier CSV est produit pour une relecture HUMAINE.

Coût : ~60 appels au LLM (quota journalier : 100). Les appels sont faits hors du suivi par
étudiant (LLM brut, comme les autres scripts).

Usage (backend, venv activé, Docker lancé, cours indexés) :  python -m scripts.ml.eval_rag_answers
"""

import csv
import json
import statistics
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from app.ai.llm.nvidia import get_llm_provider
from app.ai.nlp.intent import classify_intent
from app.ai.rag.embeddings import get_embedding_provider
from app.ai.rag.pipeline import RAGPipeline
from app.ai.rag.vector_store import get_vector_store

ROOT = Path(__file__).resolve().parents[3]
IN_SCOPE = ROOT / "datasets" / "retrieval" / "test.jsonl"
OUT_SCOPE = ROOT / "datasets" / "rag" / "out_of_scope.jsonl"
OUT_DIR = ROOT / "ml_models" / "rag_eval"
MODES = ("grounded", "out_of_scope", "small_talk")


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cases = [{**t, "expected": "grounded"} for t in load(IN_SCOPE)] + load(OUT_SCOPE)
    pipeline = RAGPipeline(get_vector_store(), get_embedding_provider(), get_llm_provider())

    rows = []
    for i, case in enumerate(cases, 1):
        detected = classify_intent(case["question"])
        intent = detected.intent
        r = pipeline.answer(case["question"], intent=intent, intent_method=detected.method)
        cited = [f"{s.source_path}#{s.section}" for s in r.sources]
        relevant = set(case.get("relevant", []))
        rows.append({
            "question": case["question"], "expected": case["expected"], "mode": r.mode, "intent": intent, "domain": case.get("domain"), "off_domain": r.off_domain,
            "best_score": r.best_score, "cited": cited, "relevant": sorted(relevant),
            "n_cited_relevant": sum(c in relevant for c in cited), "invalid_citations": r.invalid_citations,
            "tokens": (r.prompt_tokens or 0) + (r.completion_tokens or 0), "total_s": r.timings.get("total_s"),
            "answer": r.answer,
        })
        print(f"{i:2}/{len(cases)} [{r.mode:12}] attendu {case['expected']:12} | {case['question'][:60]}")

    confusion = Counter((row["expected"], row["mode"]) for row in rows)
    grounded_ok = [r for r in rows if r["expected"] == "grounded" and r["mode"] == "grounded"]
    all_cited = [c for r in grounded_ok for c in r["cited"]]
    results = {
        "n": len(rows),
        "mode_accuracy": round(sum(r["expected"] == r["mode"] for r in rows) / len(rows), 3),
        "mode_accuracy_by_expected": {
            m: round(sum(r["mode"] == m for r in rows if r["expected"] == m) / max(1, sum(r["expected"] == m for r in rows)), 3)
            for m in MODES},
        "confusion": {f"{e} -> {m}": n for (e, m), n in sorted(confusion.items())},
        "grounded_with_citation": round(sum(bool(r["cited"]) for r in grounded_ok) / max(1, len(grounded_ok)), 3),
        "cited_source_precision": round(sum(r["n_cited_relevant"] for r in grounded_ok) / max(1, len(all_cited)), 3),
        "answers_citing_a_relevant_section": round(sum(r["n_cited_relevant"] > 0 for r in grounded_ok) / max(1, len(grounded_ok)), 3),
        "mean_sources_cited": round(len(all_cited) / max(1, len(grounded_ok)), 2),
        "answers_with_invented_citations": sum(bool(r["invalid_citations"]) for r in rows),
        "citations_in_non_grounded": sum(bool(r["cited"]) for r in rows if r["mode"] != "grounded"),
        # hors cours : le refus imposé (hors informatique) est-il appliqué à bon escient ?
        "off_domain_refused": f'{sum(r["off_domain"] for r in rows if r["domain"] == "autre")}/{sum(r["domain"] == "autre" for r in rows)}',
        "computing_wrongly_refused": f'{sum(r["off_domain"] for r in rows if r["domain"] == "informatique")}/{sum(r["domain"] == "informatique" for r in rows)}',
        "latency_s_median": statistics.median(r["total_s"] for r in rows),
        "tokens_total": sum(r["tokens"] for r in rows),
    }
    (OUT_DIR / "results.json").write_text(json.dumps({
        "date": datetime.now(UTC).isoformat(timespec="seconds"), "model": pipeline.llm.model if hasattr(pipeline.llm, "model") else None,
        "results": results, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")

    # Fichier de relecture humaine (fidélité) : 1 ligne par réponse fondée, colonnes à remplir.
    with (OUT_DIR / "faithfulness_review.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["question", "reponse", "sources_citees", "fidele (oui/partiel/non)", "correcte (oui/partiel/non)", "commentaire"])
        for r in grounded_ok:
            w.writerow([r["question"], r["answer"], " | ".join(r["cited"]), "", "", ""])

    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
