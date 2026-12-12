"""Tests de l'intégration du modèle de maîtrise (modèle miniature entraîné pour le test)."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from app.ai.ml.mastery_features import FEATURES
from app.ai.ml.mastery_model import MasteryModel, get_mastery_model
from app.services import progress_service
from tests.test_db.test_progress import answer_all, make_mcq_exercise, student  # noqa: F401 (fixture)


def tiny_model(tmp_path: Path) -> Path:
    """Régression logistique sur données jouets : plus le taux de réussite est élevé, plus P(réussite) est haute."""
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.random((400, len(FEATURES))), columns=FEATURES)
    y = (X["success_rate"] + 0.1 * rng.standard_normal(400) > 0.5).astype(int)
    path = tmp_path / "model.joblib"
    joblib.dump({"model": LogisticRegression().fit(X, y), "features": FEATURES,
                 "metadata": {"chosen_model": "test"}}, path)
    return path


def test_missing_model_disables_ml(tmp_path):
    assert get_mastery_model.__wrapped__(tmp_path / "absent.joblib") is None


def test_corrupted_model_does_not_crash(tmp_path):
    bad = tmp_path / "model.joblib"
    bad.write_bytes(b"pas un modele")
    assert get_mastery_model.__wrapped__(bad) is None


def test_predictions_follow_success(tmp_path):
    model = get_mastery_model.__wrapped__(tiny_model(tmp_path))
    assert isinstance(model, MasteryModel) and model.name == "test"
    low, high = model.predict_many([([0, 0, 0, 0], [0, 0, 0, 0]), ([1, 1, 1, 1], [1, 1, 1, 1])])
    assert 0 <= low < high <= 1


def test_progress_includes_ml_probability_when_model_available(db, student, tmp_path, monkeypatch):  # noqa: F811
    model = get_mastery_model.__wrapped__(tiny_model(tmp_path))
    monkeypatch.setattr(progress_service, "get_mastery_model", lambda: model)
    ex = make_mcq_exercise(db, student, "poo")
    answer_all(db, student, ex, "A")
    [ch] = progress_service.get_chapters_progress(db, student.id)
    assert ch.ml_success_probability is not None and 0 <= ch.ml_success_probability <= 1

    monkeypatch.setattr(progress_service, "get_mastery_model", lambda: None)
    [ch] = progress_service.get_chapters_progress(db, student.id)
    assert ch.ml_success_probability is None          # sans modèle, l'application fonctionne toujours
