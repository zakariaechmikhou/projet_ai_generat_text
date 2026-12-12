"""Entraînement et évaluation du modèle de prédiction de maîtrise sur ASSISTments 2009-2010.

Tâche : prédire si un élève réussit sa prochaine réponse sur une notion, à partir de son
historique antérieur (prédiction simplifiée inspirée du Knowledge Tracing).

Protocole :
1. Nettoyage : lignes sans compétence retirées ; doublons d'une même réponse (problèmes
   multi-compétences) retirés ; seuls les problèmes principaux (original = 1) sont gardés.
2. Variables : app/ai/ml/mastery_features.py (identiques à celles calculées dans le tuteur).
3. Découpage PAR ÉLÈVE (80 % / 20 %) : aucun élève n'apparaît à la fois en entraînement et en
   test, sinon le modèle « reconnaîtrait » les élèves et les scores seraient trop optimistes.
4. Validation croisée par groupes (3 plis, par élève) sur l'entraînement : stabilité des scores.
5. Comparaison sur le test : classe majoritaire, RÈGLE de la phase 13, régression logistique,
   Random Forest, et Random Forest « complet » (avec variables propres à ASSISTments : temps
   de réponse, indices — non disponibles dans le tuteur, pour analyse uniquement).
6. Sauvegarde : modèle retenu (.joblib), métriques (JSON), figures (PNG), rapport (Markdown).

Usage (backend, venv activé, après download_assistments) :  python -m scripts.ml.train_mastery
"""

import json
import platform
import time
from datetime import UTC, datetime
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")  # génération des figures sans affichage
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    RocCurveDisplay,
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.ai.ml.mastery_features import FEATURES, add_features
from scripts.ml.download_assistments import CSV_NAME, RAW_DIR, SHA256

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "ml_models" / "mastery_prediction"
SEED = 42
EXTRA = ["log_prior_time", "prior_hint_rate"]  # variables propres à ASSISTments (analyse seulement)
LABELS = {
    "rule_phase13": "Règle phase 13",
    "logistic_regression": "Régression logistique",
    "random_forest": "Random Forest",
    "random_forest_full": "Random Forest + temps/indices",
}


def load_and_clean() -> tuple[pd.DataFrame, dict]:
    cols = ["order_id", "user_id", "skill_id", "correct", "original", "ms_first_response", "hint_count"]
    df = pd.read_csv(RAW_DIR / CSV_NAME, encoding="latin-1", usecols=cols, low_memory=False)
    stats = {"rows_raw": len(df)}
    df = df.dropna(subset=["skill_id"])
    stats["rows_with_skill"] = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first")
    stats["rows_dedup"] = len(df)
    df = df[df["original"] == 1]
    stats["rows_final"] = len(df)
    df["skill_id"] = df["skill_id"].astype(int)
    stats.update(students=int(df.user_id.nunique()), skills=int(df.skill_id.nunique()),
                 success_rate=round(float(df.correct.mean()), 4))
    return df, stats


def add_extra_features(df: pd.DataFrame) -> pd.DataFrame:
    """Variables ASSISTments seulement : temps de 1re réponse et indices, moyennés sur le passé."""
    g = df.groupby(["user_id", "skill_id"], sort=False)
    t = np.log1p(df["ms_first_response"].clip(lower=0, upper=600_000))
    h = (df["hint_count"] > 0).astype(float)
    n = g.cumcount()
    df["log_prior_time"] = ((t.groupby([df.user_id, df.skill_id]).cumsum() - t) / n.replace(0, np.nan)).fillna(t.median())
    df["prior_hint_rate"] = ((h.groupby([df.user_id, df.skill_id]).cumsum() - h) / n.replace(0, np.nan)).fillna(0.0)
    return df


def scores(y: np.ndarray, p: np.ndarray, threshold: float = 0.5) -> dict:
    pred = (p >= threshold).astype(int)
    p_clip = np.clip(p, 1e-6, 1 - 1e-6)
    return {
        "auc": round(float(roc_auc_score(y, p)), 4),
        "accuracy": round(float(accuracy_score(y, pred)), 4),
        "f1": round(float(f1_score(y, pred)), 4),
        "log_loss": round(float(log_loss(y, p_clip)), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
        "threshold": round(float(threshold), 3),
    }


def best_threshold(y: np.ndarray, s: np.ndarray) -> float:
    """Seuil qui maximise l'exactitude SUR L'ENTRAÎNEMENT (pour la règle, dont l'échelle n'est pas une probabilité)."""
    grid = np.linspace(0.05, 0.95, 91)
    return float(max(grid, key=lambda th: accuracy_score(y, (s >= th).astype(int))))


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df, data_stats = load_and_clean()
    print("Données :", data_stats)
    df = add_extra_features(add_features(df))

    split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    tr_idx, te_idx = next(split.split(df, groups=df["user_id"]))
    train, test = df.iloc[tr_idx], df.iloc[te_idx]
    assert not set(train.user_id) & set(test.user_id), "un élève est à la fois en entraînement et en test"
    y_tr, y_te = train["correct"].to_numpy(), test["correct"].to_numpy()
    print(f"Entraînement : {len(train)} réponses ({train.user_id.nunique()} élèves) | "
          f"test : {len(test)} réponses ({test.user_id.nunique()} élèves)")

    models = {
        "logistic_regression": (make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), FEATURES),
        "random_forest": (RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_leaf=50,
                                                 n_jobs=-1, random_state=SEED), FEATURES),
        "random_forest_full": (RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_leaf=50,
                                                      n_jobs=-1, random_state=SEED), FEATURES + EXTRA),
    }

    results: dict[str, dict] = {}
    p_major = np.full(len(y_te), y_tr.mean())
    results["majority_class"] = scores(y_te, p_major) | {"auc": 0.5}
    th_rule = best_threshold(y_tr, train["rule_mastery"].to_numpy())
    results["rule_phase13"] = scores(y_te, test["rule_mastery"].to_numpy(), th_rule)

    cv = GroupKFold(n_splits=3)
    probas = {"rule_phase13": test["rule_mastery"].to_numpy()}
    for name, (model, feats) in models.items():
        cv_auc = []
        for f_tr, f_va in cv.split(train, groups=train["user_id"]):
            m = sklearn.base.clone(model).fit(train.iloc[f_tr][feats], y_tr[f_tr])
            cv_auc.append(roc_auc_score(y_tr[f_va], m.predict_proba(train.iloc[f_va][feats])[:, 1]))
        model.fit(train[feats], y_tr)
        p = model.predict_proba(test[feats])[:, 1]
        probas[name] = p
        results[name] = scores(y_te, p) | {"cv_auc_mean": round(float(np.mean(cv_auc)), 4),
                                            "cv_auc_std": round(float(np.std(cv_auc)), 4)}
        print(f"{name:22s} AUC test {results[name]['auc']:.4f} | CV {np.mean(cv_auc):.4f} ± {np.std(cv_auc):.4f}")

    # Modèle retenu pour l'application : le meilleur AUC parmi ceux qui n'utilisent QUE des variables transférables
    chosen = max(["logistic_regression", "random_forest"], key=lambda k: results[k]["auc"])
    chosen_model = models[chosen][0]

    # --- Figures ---
    fig, ax = plt.subplots(figsize=(6, 5))
    for name in ["rule_phase13", "logistic_regression", "random_forest", "random_forest_full"]:
        RocCurveDisplay.from_predictions(y_te, probas[name], name=LABELS[name], ax=ax)  # l'AUC est ajoutée par sklearn
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="Hasard (AUC = 0.5)")
    ax.set_xlabel("Taux de faux positifs")
    ax.set_ylabel("Taux de vrais positifs")
    ax.set_title("Courbes ROC — prédiction de la réussite (test, par élève)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "roc_curves.png", dpi=150)

    cm = confusion_matrix(y_te, (probas[chosen] >= 0.5).astype(int))
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, f"{v}", ha="center", va="center", color="white" if v > cm.max() / 2 else "black")
    ax.set_xticks([0, 1], ["prédit : échec", "prédit : réussite"])
    ax.set_yticks([0, 1], ["réel : échec", "réel : réussite"])
    ax.set_title(f"Matrice de confusion — {chosen}")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "confusion_matrix.png", dpi=150)

    rf = models["random_forest"][0]
    imp = pd.Series(rf.feature_importances_, index=FEATURES).sort_values()
    fig, ax = plt.subplots(figsize=(6, 4))
    imp.plot.barh(ax=ax, color="#14b8a6")
    ax.set_title("Importance des variables (Random Forest)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "feature_importance.png", dpi=150)

    # --- Sauvegarde ---
    metadata = {
        "task": "P(réussite de la prochaine réponse sur une notion | historique antérieur)",
        "dataset": "ASSISTments 2009-2010 skill builder (corrected)", "dataset_sha256": SHA256,
        "data": data_stats, "split": "GroupShuffleSplit par élève, 80/20, seed 42",
        "n_train": int(len(train)), "n_test": int(len(test)),
        "chosen_model": chosen, "features": FEATURES, "results": results,
        "feature_importance_rf": {k: round(float(v), 4) for k, v in imp.sort_values(ascending=False).items()},
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__, "pandas": pd.__version__},
        "duration_s": round(time.time() - t0, 1),
    }
    joblib.dump({"model": chosen_model, "features": FEATURES, "metadata": metadata}, OUT_DIR / "model.joblib")
    (OUT_DIR / "metrics.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nModèle retenu pour le tuteur : {chosen} | durée {metadata['duration_s']} s")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
