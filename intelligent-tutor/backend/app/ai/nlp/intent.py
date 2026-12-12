"""Détection de l'intention d'un message étudiant (module 1), utilisée par le chat.

Stratégie déployée (évaluée en phase 14, F1 macro 0,931 sur 90 questions écrites à la main) :
1. RÈGLES d'abord : quand un mot-clé se déclenche, elles ont raison à 96 % ;
2. sinon, CLASSIFIEUR ML (TF-IDF mots + caractères, SVM linéaire calibré) ;
3. sans modèle disponible : « OTHER » (le chat fonctionne quand même).

Sécurité : comme pour le modèle de maîtrise, on ne charge que le fichier produit par notre
script d'entraînement (scripts.ml.train_intent), à un chemin fixe.
"""

import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

import joblib
from pydantic import BaseModel

from app.ai.nlp.intent_rules import match_rules

logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).resolve().parents[4] / "ml_models" / "intent_classifier" / "model.joblib"

Intent = Literal["CONCEPT_DEFINITION", "EXPLANATION", "EXERCISE_GENERATION", "ANSWER_CORRECTION", "COURSE_SUMMARY", "OTHER"]


class IntentResult(BaseModel):
    intent: Intent
    method: Literal["rules", "ml", "default"]
    confidence: float | None = None  # probabilité du modèle (None pour les règles)


@lru_cache
def get_intent_model(path: Path = MODEL_PATH):
    if not path.exists():
        logger.info("Classifieur d'intentions absent (%s) : règles seules. Lancer python -m scripts.ml.train_intent.", path)
        return None
    try:
        return joblib.load(path)["model"]
    except Exception:  # noqa: BLE001
        logger.exception("Impossible de charger le classifieur d'intentions %s", path)
        return None


def classify_intent(text: str) -> IntentResult:
    rule = match_rules(text)
    if rule is not None:
        return IntentResult(intent=rule, method="rules")
    model = get_intent_model()
    if model is None:
        return IntentResult(intent="OTHER", method="default")
    proba = model.predict_proba([text])[0]
    best = int(proba.argmax())
    return IntentResult(intent=model.classes_[best], method="ml", confidence=round(float(proba[best]), 3))
