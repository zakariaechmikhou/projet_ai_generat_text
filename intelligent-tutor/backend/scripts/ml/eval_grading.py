"""Correction automatique contre correction HUMAINE (phase 16.3, cahier des charges § 12).

Jeu : datasets/grading/items.jsonl — 8 questions ouvertes avec barème et réponse de référence,
3 réponses chacune (bonne / partielle / fausse). ⚠️ Réponses rédigées par l'assistant IA
(données SYNTHÉTIQUES, pas de vraies copies d'étudiants) ; les notes HUMAINES viennent de l'étudiant.

Protocole « à l'aveugle » :
1. `prepare` : le LLM corrige les 24 réponses (correcteur du tuteur, médiane de 3 corrections) →
   ml_models/grading_eval/llm_grades.json ; et crée la grille humaine human_grades.csv
   SANS les notes du LLM, dans un ordre mélangé. Le correcteur humain ne regarde pas le JSON.
2. L'humain remplit la colonne « note_humaine » dans Excel (demi-points autorisés).
3. `compare` : MAE, RMSE, corrélations, accord exact et à ±0,5 point.

Usage (backend, venv activé) :
    python -m scripts.ml.eval_grading prepare
    python -m scripts.ml.eval_grading compare
    python -m scripts.ml.eval_grading compare --second-ai   # accord avec un 2e correcteur IA (pas humain)
"""

import argparse
import csv
import json
import math
import random
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ITEMS = ROOT / "datasets" / "grading" / "items.jsonl"
OUT_DIR = ROOT / "ml_models" / "grading_eval"
LLM_FILE = OUT_DIR / "llm_grades.json"
HUMAN_FILE = OUT_DIR / "human_grades.csv"
MAP_FILE = OUT_DIR / "copy_ids.json"  # numéro de copie neutre → identifiant (q7a…) : la qualité ne se devine pas
QUALITY = {"a": "bonne", "b": "partielle", "c": "fausse"}


def load_items() -> list[dict]:
    rows = []
    for line in ITEMS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            q = json.loads(line)
            for key, answer in q["answers"].items():
                rows.append({"id": f"{q['qid']}{key}", "quality": QUALITY[key], "answer": answer, **q})
    return rows


def prepare() -> None:
    from app.ai.evaluation.open_grader import grade_open_answer
    from app.ai.llm.nvidia import get_llm_provider
    from app.ai.llm.structured import StructuredOutputError

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items = load_items()
    llm = get_llm_provider()
    # Reprise : les copies déjà corrigées sont conservées (sauvegarde après chaque copie).
    saved = json.loads(LLM_FILE.read_text(encoding="utf-8")) if LLM_FILE.exists() else {}
    grades, failures = saved.get("grades", {}), saved.get("failures", {})
    for i, it in enumerate(items, 1):
        if it["id"] in grades:
            continue
        try:
            g = grade_open_answer(llm, it["statement"], it["reference_answer"], it["rubric"], it["max_points"], it["answer"])
        except StructuredOutputError as e:  # JSON invalide 3 fois : noté comme échec (le tuteur renverrait une erreur 503)
            failures[it["id"]] = failures.get(it["id"], 0) + 1
            print(f"{i:2}/{len(items)} {it['id']} ÉCHEC : {str(e)[:100]}")
        else:
            grades[it["id"]] = {"score": g.score, "max": it["max_points"], "spread": g.score_spread,
                                "criteria": [c.model_dump() for c in g.criteria_scores or []], "feedback": g.feedback}
            print(f"{i:2}/{len(items)} {it['id']} corrigée")
        LLM_FILE.write_text(json.dumps({"date": datetime.now(UTC).isoformat(timespec="seconds"), "model": getattr(llm, "model", None),
                                        "grades": grades, "failures": failures}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(grades)}/{len(items)} copies corrigées ; échecs (copie : nombre) : {failures}")

    if HUMAN_FILE.exists():
        print(f"{HUMAN_FILE.name} existe déjà : non écrasé (tes notes sont conservées).")
        return
    random.Random(16).shuffle(items)  # ordre mélangé : la qualité attendue ne se devine pas à la position
    with HUMAN_FILE.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["copie", "question", "bareme", "reponse_de_reference", "reponse_etudiant", "note_max", "note_humaine"])
        for n, it in enumerate(items, 1):
            bareme = " | ".join(f"{c['criterion']} ({c['points']} pt) : {c['description']}" for c in it["rubric"])
            w.writerow([n, it["statement"], bareme, it["reference_answer"], it["answer"], it["max_points"], ""])
    MAP_FILE.write_text(json.dumps({str(n): it["id"] for n, it in enumerate(items, 1)}, indent=1), encoding="utf-8")
    print(f"Grille à remplir : {HUMAN_FILE}")


def pearson(x: list[float], y: list[float]) -> float:
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sx, sy = math.sqrt(sum((a - mx) ** 2 for a in x)), math.sqrt(sum((b - my) ** 2 for b in y))
    return sxy / (sx * sy) if sx and sy else float("nan")


def ranks(v: list[float]) -> list[float]:
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1  # rang moyen pour les ex æquo
        i = j + 1
    return r


def compare_scores(human: list[float], llm: list[float], max_points: list[float]) -> dict:
    """Écarts en points ET en proportion de la note maximale (les questions sont sur 2 ou 3)."""
    diff = [b - a for a, b in zip(human, llm)]
    norm_h = [a / m for a, m in zip(human, max_points)]
    norm_l = [b / m for b, m in zip(llm, max_points)]
    return {
        "n": len(human),
        "mae_points": round(sum(abs(d) for d in diff) / len(diff), 3),
        "rmse_points": round(math.sqrt(sum(d * d for d in diff) / len(diff)), 3),
        "mae_pct_of_max": round(100 * sum(abs(a - b) for a, b in zip(norm_h, norm_l)) / len(diff), 1),
        "bias_points": round(sum(diff) / len(diff), 3),  # > 0 : le LLM note plus généreusement
        "pearson": round(pearson(norm_h, norm_l), 3),
        "spearman": round(pearson(ranks(norm_h), ranks(norm_l)), 3),
        "exact_agreement": round(sum(d == 0 for d in diff) / len(diff), 3),
        "within_half_point": round(sum(abs(d) <= 0.5 for d in diff) / len(diff), 3),
    }


def compare(second_ai: bool = False) -> None:
    """Par défaut : LLM du tuteur contre notes HUMAINES. Avec --second-ai : contre les notes d'un
    second correcteur IA (assistant_grades.csv) — accord entre deux IA, PAS une validation humaine."""
    llm = json.loads(LLM_FILE.read_text(encoding="utf-8"))["grades"]
    path, column = (OUT_DIR / "assistant_grades.csv", "note_assistant") if second_ai else (HUMAN_FILE, "note_humaine")
    with path.open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f, delimiter=";") if r[column].strip()]
    assert rows, f"aucune note : remplir la colonne {column} de {path.name}"
    human = [float(r[column].replace(",", ".")) for r in rows]
    for r, h in zip(rows, human):
        assert 0 <= h <= float(r["note_max"]), f"copie {r['copie']} : note {h} hors de [0, {r['note_max']}]"
    copy_ids = json.loads(MAP_FILE.read_text(encoding="utf-8"))
    ids = [copy_ids[r["copie"]] for r in rows]
    result = compare_scores(human, [llm[i]["score"] for i in ids], [llm[i]["max"] for i in ids])
    result["per_quality"] = {
        q: compare_scores([h for h, i in zip(human, ids) if i.endswith(k)], [llm[i]["score"] for i in ids if i.endswith(k)],
                          [llm[i]["max"] for i in ids if i.endswith(k)])
        for k, q in QUALITY.items() if any(i.endswith(k) for i in ids)}
    result["largest_gaps"] = sorted(({"id": i, "copie": c, "human": h, "llm": llm[i]["score"], "max": llm[i]["max"]}
                                     for i, c, h in zip(ids, [r["copie"] for r in rows], human)), key=lambda g: -abs(g["llm"] - g["human"]))[:5]
    result["reference_grader"] = "second correcteur IA (assistant Claude) — PAS humain" if second_ai else "humain"
    (OUT_DIR / ("comparison_second_ai.json" if second_ai else "comparison.json")).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "compare"])
    parser.add_argument("--second-ai", action="store_true", help="comparer à assistant_grades.csv (2e correcteur IA)")
    a = parser.parse_args()
    prepare() if a.action == "prepare" else compare(a.second_ai)
