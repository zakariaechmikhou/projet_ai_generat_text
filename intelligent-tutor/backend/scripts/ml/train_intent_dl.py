"""Expérience Deep Learning pour la classification d'intentions (phase 15), même protocole que la phase 14.

Données : entraînement = datasets/intents/train.csv (498, semi-synthétique) ; test = test.csv (90, à la main).

Méthodes :
A. Embeddings de phrases e5-base (Transformer pré-entraîné, GELÉ) + régression logistique.
   C choisi par validation croisée stratifiée (5 plis) sur l'entraînement uniquement.
B. FINE-TUNING de CamemBERT (camembert-base, 110 M paramètres, pré-entraîné sur du français) :
   tous les poids sont réentraînés sur nos 498 questions, avec une tête de classification à 6 classes.
   Hyperparamètres FIXÉS à l'avance (pas de recherche sur le test) : 4 époques, lr 3e-5, lots de 16,
   séquences de 64 tokens, AdamW + décroissance linéaire. 10 % de l'entraînement servent de validation
   pour suivre l'apprentissage. CPU uniquement (pas de CUDA) : quelques minutes.
Chacune est aussi évaluée en « règles d'abord, puis modèle » (stratégie déployée en phase 14).

Usage (backend, venv activé) :  python -m scripts.ml.train_intent_dl [--skip-camembert]
"""

import argparse
import json
import random
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from app.ai.nlp.intent_rules import INTENTS, match_rules
from app.ai.rag.embeddings import LocalEmbeddingProvider

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "datasets" / "intents"
OUT_DIR = ROOT / "ml_models" / "intent_classifier"
SEED = 42


def scores(y, p) -> dict:
    return {"accuracy": round(accuracy_score(y, p), 4), "f1_macro": round(f1_score(y, p, average="macro"), 4)}


def with_rules(texts: pd.Series, model_pred) -> pd.Series:
    return texts.map(match_rules).fillna(pd.Series(model_pred, index=texts.index))


def experiment_e5(train, test) -> dict:
    e5 = LocalEmbeddingProvider()
    t0 = time.perf_counter()
    X_tr = np.array(e5._encode(train.text.tolist(), "query"))
    X_te = np.array(e5._encode(test.text.tolist(), "query"))
    encode_s = time.perf_counter() - t0
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_res = {C: cross_val_score(LogisticRegression(C=C, max_iter=3000, class_weight="balanced"),
                                 X_tr, train.label, cv=cv, scoring="f1_macro").mean() for C in (0.3, 1, 3, 10, 30)}
    best_C = max(cv_res, key=cv_res.get)
    clf = LogisticRegression(C=best_C, max_iter=3000, class_weight="balanced").fit(X_tr, train.label)
    pred = clf.predict(X_te)
    return {
        "method": "e5-base (gelé) + régression logistique", "best_C": best_C,
        "cv_f1_macro": round(cv_res[best_C], 4), "test": scores(test.label, pred),
        "test_rules_first": scores(test.label, with_rules(test.text, pred)),
        "encode_s": round(encode_s, 1),
    }


def experiment_camembert(train, test, epochs: int = 4, lr: float = 3e-5) -> dict:
    from torch.utils.data import DataLoader
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

    random.seed(SEED), np.random.seed(SEED), torch.manual_seed(SEED)
    name, batch, max_len = "almanach/camembert-base", 16, 64
    label2id = {lab: i for i, lab in enumerate(INTENTS)}
    tr, va = train_test_split(train, test_size=0.1, stratify=train.label, random_state=SEED)

    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(
        name, num_labels=len(INTENTS), id2label=dict(enumerate(INTENTS)), label2id=label2id)

    def batches(df, shuffle):
        rows = list(zip(df.text, df.label.map(label2id)))
        return DataLoader(rows, batch_size=batch, shuffle=shuffle,
                          collate_fn=lambda b: (tok([t for t, _ in b], padding=True, truncation=True,
                                                    max_length=max_len, return_tensors="pt"),
                                                torch.tensor([y for _, y in b])))

    def predict(texts: list[str]) -> list[str]:
        model.eval()
        out = []
        with torch.no_grad():
            for i in range(0, len(texts), 32):
                enc = tok(texts[i:i + 32], padding=True, truncation=True, max_length=max_len, return_tensors="pt")
                out += model(**enc).logits.argmax(-1).tolist()
        return [INTENTS[i] for i in out]

    train_loader = batches(tr, shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = epochs * len(train_loader)
    scheduler = get_linear_schedule_with_warmup(optimizer, int(0.1 * steps), steps)
    history = []
    t0 = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        total = 0.0
        for enc, y in train_loader:
            optimizer.zero_grad()
            loss = model(**enc, labels=y).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            total += loss.item()
        val_f1 = f1_score(va.label, predict(va.text.tolist()), average="macro")
        history.append({"epoch": epoch, "train_loss": round(total / len(train_loader), 4), "val_f1_macro": round(val_f1, 4)})
        print(f"  époque {epoch} : perte {history[-1]['train_loss']} | F1 validation {val_f1:.3f} | {time.perf_counter() - t0:.0f} s")
    train_s = time.perf_counter() - t0

    t1 = time.perf_counter()
    pred = predict(test.text.tolist())
    infer_ms = (time.perf_counter() - t1) / len(test) * 1000
    return {
        "method": "fine-tuning CamemBERT-base", "model": name,
        "hyperparameters": {"epochs": epochs, "lr": lr, "batch": batch, "max_len": max_len, "optimizer": "AdamW",
                            "warmup": "10 %", "weight_decay": 0.01},
        "n_parameters_M": round(sum(p.numel() for p in model.parameters()) / 1e6, 1),
        "history": history, "train_s_cpu": round(train_s, 1), "inference_ms_per_question": round(infer_ms, 1),
        "test": scores(test.label, pred), "test_rules_first": scores(test.label, with_rules(test.text, pred)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-camembert", action="store_true")
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--lr", type=float, default=3e-5)
    parser.add_argument("--out", default="dl_experiments.json")
    args = parser.parse_args()
    train = pd.read_csv(DATA_DIR / "train.csv")
    test = pd.read_csv(DATA_DIR / "test.csv")
    results = {"date": datetime.now(UTC).isoformat(timespec="seconds"), "torch": torch.__version__}

    print("A. Embeddings e5 + régression logistique")
    results["e5_logreg"] = experiment_e5(train, test)
    print("  ", results["e5_logreg"]["test"], "| règles d'abord :", results["e5_logreg"]["test_rules_first"])
    if not args.skip_camembert:
        print("B. Fine-tuning CamemBERT (CPU)")
        results["camembert"] = experiment_camembert(train, test, args.epochs, args.lr)
        print("  ", results["camembert"]["test"], "| règles d'abord :", results["camembert"]["test_rules_first"])

    phase14 = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))["test_results"]
    results["reference_phase14"] = phase14
    (OUT_DIR / args.out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
