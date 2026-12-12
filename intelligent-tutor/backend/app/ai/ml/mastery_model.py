"""Chargement et utilisation du modèle de prédiction de maîtrise (entraîné par scripts.ml.train_mastery).

Le modèle prédit P(réussite de la prochaine réponse | historique). Il est OPTIONNEL : si le
fichier n'existe pas (dépôt fraîchement cloné, modèle non encore entraîné), l'application
fonctionne normalement et n'affiche simplement pas la prédiction ML.

Sécurité : joblib utilise pickle, qui peut exécuter du code au chargement. On ne charge donc
QUE le fichier produit par notre propre script d'entraînement, à un chemin fixe du projet ;
jamais un fichier fourni par un utilisateur.
"""

import logging
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from app.ai.ml.mastery_features import features_from_history

logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).resolve().parents[4] / "ml_models" / "mastery_prediction" / "model.joblib"


class MasteryModel:
    def __init__(self, bundle: dict) -> None:
        self.model = bundle["model"]
        self.features: list[str] = bundle["features"]
        self.metadata: dict = bundle.get("metadata", {})

    @property
    def name(self) -> str:
        return self.metadata.get("chosen_model", "inconnu")

    def predict_many(self, histories: list[tuple[list[int], list[int]]]) -> list[float]:
        """Probabilités de réussite pour plusieurs couples (historique de la notion, historique global)."""
        if not histories:
            return []
        rows = [features_from_history(skill, user) for skill, user in histories]
        X = pd.DataFrame(rows, columns=self.features)
        return [round(float(p), 3) for p in self.model.predict_proba(X)[:, 1]]

    def predict(self, skill_history: list[int], user_history: list[int]) -> float:
        return self.predict_many([(skill_history, user_history)])[0]


@lru_cache
def get_mastery_model(path: Path = MODEL_PATH) -> MasteryModel | None:
    if not path.exists():
        logger.info("Modèle de maîtrise absent (%s) : prédiction ML désactivée. "
                    "Lancer python -m scripts.ml.train_mastery pour l'entraîner.", path)
        return None
    try:
        return MasteryModel(joblib.load(path))
    except Exception:  # noqa: BLE001 - un modèle illisible ne doit pas casser l'application
        logger.exception("Impossible de charger le modèle de maîtrise %s", path)
        return None
