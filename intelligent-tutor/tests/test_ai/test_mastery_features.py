"""Cohérence entraînement / application des variables du modèle de maîtrise.

La version vectorisée (pandas, entraînement) et la version Python pure (application) doivent
produire EXACTEMENT les mêmes valeurs pour chaque réponse : sinon le modèle serait utilisé dans
l'application avec des variables différentes de celles vues pendant l'apprentissage.
"""

import random

import pandas as pd
import pytest

from app.ai.ml.mastery_features import FEATURES, add_features, features_from_history


def random_interactions(seed: int, n_users: int = 6, n_skills: int = 4, n_rows: int = 300) -> pd.DataFrame:
    rng = random.Random(seed)
    return pd.DataFrame({
        "order_id": range(n_rows),
        "user_id": [rng.randrange(n_users) for _ in range(n_rows)],
        "skill_id": [rng.randrange(n_skills) for _ in range(n_rows)],
        "correct": [int(rng.random() < 0.6) for _ in range(n_rows)],
    })


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_vectorized_and_python_features_are_identical(seed):
    df = add_features(random_interactions(seed))
    skill_hist: dict[tuple, list[int]] = {}
    user_hist: dict[int, list[int]] = {}
    for row in df.itertuples(index=False):   # df est trié par (élève, ordre)
        expected = features_from_history(skill_hist.get((row.user_id, row.skill_id), []),
                                         user_hist.get(row.user_id, []))
        for name in FEATURES:
            assert getattr(row, name) == pytest.approx(expected[name], abs=1e-9), (name, row)
        skill_hist.setdefault((row.user_id, row.skill_id), []).append(row.correct)
        user_hist.setdefault(row.user_id, []).append(row.correct)


def test_no_information_from_the_current_answer():
    """La réponse en cours ne doit pas influencer ses propres variables (pas de fuite)."""
    a = add_features(pd.DataFrame({"order_id": [1, 2], "user_id": [1, 1], "skill_id": [1, 1], "correct": [1, 0]}))
    b = add_features(pd.DataFrame({"order_id": [1, 2], "user_id": [1, 1], "skill_id": [1, 1], "correct": [1, 1]}))
    assert a.loc[1, FEATURES].tolist() == b.loc[1, FEATURES].tolist()


def test_first_answer_defaults():
    f = features_from_history([], [])
    assert f["n_prior"] == 0 and f["ewma"] == 0.5 and f["rule_mastery"] == 0 and f["success_rate"] == 0.5
