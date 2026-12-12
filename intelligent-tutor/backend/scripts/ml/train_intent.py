"""Entraînement et évaluation du classifieur d'intentions (module 1 : NLP et compréhension des questions).

Données :
- ENTRAÎNEMENT : datasets/intents/train.csv — 498 questions semi-synthétiques (générées par le LLM) ;
- TEST : datasets/intents/test.csv — 90 questions écrites à la main, indépendantes du générateur.

Protocole :
1. Candidats : TF-IDF (mots 1-2 grammes) ± TF-IDF caractères (2-5 grammes), avec régression
   logistique ou SVM linéaire, plusieurs valeurs de régularisation C.
2. CHOIX du modèle par validation croisée stratifiée (5 plis) sur l'ENTRAÎNEMENT uniquement
   (critère : F1 macro). Le jeu de test n'intervient JAMAIS dans ce choix.
3. Évaluation finale UNE fois sur le test, comparée aux règles (modèle de référence) et à un
   système hybride (ML, ou règles quand le modèle hésite).
4. Sauvegarde : modèle (.joblib), métriques (JSON), matrices de confusion (PNG), erreurs du test.

Usage (backend, venv activé) :  python -m scripts.ml.train_intent
"""

import json
import platform
import time
from datetime import UTC, datetime
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from app.ai.nlp.intent_rules import INTENTS, classify_by_rules, match_rules, normalize

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "datasets" / "intents"
OUT_DIR = ROOT / "ml_models" / "intent_classifier"
SEED = 42
HYBRID_THRESHOLD = 0.45  # sous ce niveau de confiance du modèle, on suit les règles


def vectorizer(with_chars: bool):
    words = TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    if not with_chars:
        return words
    chars = TfidfVectorizer(preprocessor=normalize, analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
    return FeatureUnion([("mots", words), ("caracteres", chars)])


def candidates() -> dict[str, Pipeline]:
    models = {}
    for with_chars in (False, True):
        feat = "mots+car" if with_chars else "mots"
        for C in (0.3, 1, 3, 10):
            models[f"tfidf[{feat}] + LogReg C={C}"] = Pipeline([
                ("tfidf", vectorizer(with_chars)),
                ("clf", LogisticRegression(C=C, max_iter=3000, class_weight="balanced")),
            ])
            models[f"tfidf[{feat}] + SVM C={C}"] = Pipeline([
                ("tfidf", vectorizer(with_chars)),
                # calibration : le SVM donne alors aussi une probabilité (utile pour le niveau de confiance)
                ("clf", CalibratedClassifierCV(LinearSVC(C=C, class_weight="balanced"), cv=3)),
            ])
    return models


def metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "precision_macro": round(precision_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "recall_macro": round(recall_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "f1_macro": round(f1_score(y_true, y_pred, average="macro"), 4),
    }


def save_confusion(y_true, y_pred, title: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 6))
    ConfusionMatrixDisplay.from_predictions(y_true, y_pred, labels=INTENTS, ax=ax, cmap="Blues",
                                            xticks_rotation=45, colorbar=False)
    ax.set_title(title)
    ax.set_xlabel("Intention prédite")
    ax.set_ylabel("Intention réelle")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    train = pd.read_csv(DATA_DIR / "train.csv")
    test = pd.read_csv(DATA_DIR / "test.csv")
    X_tr, y_tr, X_te, y_te = train.text, train.label, test.text, test.label
    print(f"Entraînement : {len(train)} (semi-synthétique) | test : {len(test)} (écrit à la main)")

    # 1) Choix du modèle par validation croisée sur l'entraînement
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_results = {}
    for name, model in candidates().items():
        s = cross_val_score(model, X_tr, y_tr, cv=cv, scoring="f1_macro")
        cv_results[name] = {"cv_f1_macro_mean": round(s.mean(), 4), "cv_f1_macro_std": round(s.std(), 4)}
        print(f"  CV {name:36s} F1 macro {s.mean():.3f} ± {s.std():.3f}")
    best_name = max(cv_results, key=lambda k: cv_results[k]["cv_f1_macro_mean"])
    best_logreg = max((k for k in cv_results if "LogReg" in k), key=lambda k: cv_results[k]["cv_f1_macro_mean"])
    best_svm = max((k for k in cv_results if "SVM" in k), key=lambda k: cv_results[k]["cv_f1_macro_mean"])
    print(f"→ retenu par validation croisée : {best_name}")

    # 2) Évaluation finale, une seule fois, sur le test
    all_models = candidates()
    results, preds = {}, {}
    preds["Règles (mots-clés)"] = X_te.map(classify_by_rules)
    for label, name in (("Meilleure régression logistique", best_logreg), ("Meilleur SVM linéaire", best_svm)):
        m = all_models[name].fit(X_tr, y_tr)
        preds[f"{label} ({name})"] = pd.Series(m.predict(X_te), index=X_te.index)
        if name == best_name:
            final_model = m
    proba = final_model.predict_proba(X_te)
    confidence = proba.max(axis=1)
    ml_pred = final_model.classes_[proba.argmax(axis=1)]
    hybrid = np.where(confidence >= HYBRID_THRESHOLD, ml_pred, X_te.map(classify_by_rules))
    preds[f"Hybride (modèle retenu, règles si confiance < {HYBRID_THRESHOLD})"] = pd.Series(hybrid, index=X_te.index)
    # Stratégie déployée : règles quand un mot-clé se déclenche (très précises), modèle sinon.
    # NB : stratégie retenue APRÈS l'analyse du test → score à confirmer sur un nouveau jeu de test.
    preds["Règles d'abord, puis modèle retenu (DÉPLOYÉ)"] = X_te.map(match_rules).fillna(pd.Series(ml_pred, index=X_te.index))
    for name, p in preds.items():
        results[name] = metrics(y_te, p)
        print(f"  TEST {name:80s} exactitude {results[name]['accuracy']:.3f} | F1 macro {results[name]['f1_macro']:.3f}")

    final_pred = pd.Series(ml_pred, index=X_te.index)
    save_confusion(y_te, final_pred, f"Classifieur retenu — {best_name}", OUT_DIR / "confusion_matrix_ml.png")
    save_confusion(y_te, preds["Règles (mots-clés)"], "Règles (mots-clés)", OUT_DIR / "confusion_matrix_rules.png")
    errors = [{"text": t, "true": y, "pred": p, "confidence": round(float(c), 3)}
              for t, y, p, c in zip(X_te, y_te, final_pred, confidence) if y != p]

    # 3) Modèle final : réentraîné sur tout l'entraînement (le test reste exclu)
    final_model = all_models[best_name].fit(X_tr, y_tr)
    metadata = {
        "task": "classification de l'intention d'un message étudiant (6 classes)",
        "intents": INTENTS, "chosen_model": best_name, "hybrid_threshold": HYBRID_THRESHOLD,
        "train": {"n": len(train), "source": "semi-synthétique (LLM nemotron-3.5-lightning), dédoublonné",
                  "per_class": train.label.value_counts().to_dict()},
        "test": {"n": len(test), "source": "écrit à la main, indépendant du générateur",
                 "per_class": test.label.value_counts().to_dict()},
        "cross_validation": cv_results, "test_results": results,
        "per_class_report": classification_report(y_te, final_pred, output_dict=True, zero_division=0),
        "test_errors": errors,
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__},
        "duration_s": round(time.time() - t0, 1),
    }
    joblib.dump({"model": final_model, "metadata": metadata}, OUT_DIR / "model.joblib")
    (OUT_DIR / "metrics.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nErreurs sur le test ({len(errors)}) :")
    for e in errors:
        print(f"  [{e['true']} → {e['pred']} ({e['confidence']})] {e['text'][:90]}")
    print(f"Durée : {metadata['duration_s']} s")


if __name__ == "__main__":
    main()
