"""Évalue le classifieur d'intentions DÉPLOYÉ sur un nouveau jeu de test (phase 16.2).

Aucun réentraînement, aucun réglage : on mesure le modèle tel qu'il est en production
(ml_models/intent_classifier/model.joblib + règles), sur des messages jamais vus.

Usage (backend, venv activé) :
    python -m scripts.ml.eval_intent_testset datasets/intents/test_v2_hard.csv
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from app.ai.nlp.intent import classify_intent, get_intent_model
from app.ai.nlp.intent_rules import INTENTS, match_rules

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "ml_models" / "intent_classifier"


def scores(y, p) -> dict:
    return {"accuracy": round(accuracy_score(y, p), 4), "f1_macro": round(f1_score(y, p, average="macro", labels=INTENTS, zero_division=0), 4)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", help="chemin relatif à intelligent-tutor/ (colonnes text,label)")
    args = parser.parse_args()
    path = ROOT / args.csv
    df = pd.read_csv(path)
    unknown = set(df.label) - set(INTENTS)
    assert not unknown, f"étiquettes inconnues : {unknown}"

    model = get_intent_model()
    deployed = [classify_intent(t) for t in df.text]
    df["pred"] = [r.intent for r in deployed]
    df["method"] = [r.method for r in deployed]
    df["rule"] = df.text.map(match_rules)
    df["ml"] = model.predict(df.text.tolist()) if model is not None else None
    fired = df.rule.notna()

    results = {
        "date": datetime.now(UTC).isoformat(timespec="seconds"), "file": args.csv, "n": len(df),
        "deployed_rules_then_ml": scores(df.label, df.pred),
        "ml_alone": scores(df.label, df.ml) if model is not None else None,
        "rules_coverage": round(fired.mean(), 3),
        "rules_precision_when_fired": round((df.rule[fired] == df.label[fired]).mean(), 3) if fired.any() else None,
        "per_class": classification_report(df.label, df.pred, labels=INTENTS, output_dict=True, zero_division=0),
        "confusion": {"labels": INTENTS, "matrix": confusion_matrix(df.label, df.pred, labels=INTENTS).tolist()},
        "errors": df[df.pred != df.label][["text", "label", "pred", "method"]].to_dict("records"),
    }
    out = OUT_DIR / f"eval_{path.stem}.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{len(df)} messages — {args.csv}")
    print(f"Déployé (règles puis ML) : {results['deployed_rules_then_ml']}")
    print(f"ML seul                  : {results['ml_alone']}")
    print(f"Règles : déclenchées sur {results['rules_coverage']:.0%}, justes à {results['rules_precision_when_fired']:.0%} quand elles se déclenchent")
    print(classification_report(df.label, df.pred, labels=INTENTS, zero_division=0))
    print("Erreurs :")
    for e in results["errors"]:
        print(f"  [{e['method']:5}] attendu {e['label']:19} prédit {e['pred']:19} | {e['text']}")


if __name__ == "__main__":
    main()
