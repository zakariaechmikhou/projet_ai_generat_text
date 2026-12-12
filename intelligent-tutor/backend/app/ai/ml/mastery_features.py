"""Variables (features) du modèle de prédiction de maîtrise — UNE SEULE définition.

Ce module est utilisé :
- à l'ENTRAÎNEMENT, sur ASSISTments (version vectorisée pandas : `add_features`) ;
- dans l'APPLICATION, pour un étudiant du tuteur (version Python pure : `features_from_history`).
Un test vérifie que les deux versions donnent exactement les mêmes valeurs : c'est ce qui évite
l'écart entraînement/production (« training-serving skew »).

Tâche : prédire si l'étudiant va réussir sa PROCHAINE réponse sur une notion, à partir de
son historique AVANT cette réponse. C'est une prédiction simplifiée inspirée du Knowledge
Tracing (pas un modèle séquentiel complet de type BKT ou DKT).

Variables « transférables » (disponibles aussi bien dans ASSISTments que dans le tuteur) :
"""

import math

import pandas as pd

EWMA_ALPHA = 0.3
CONFIDENCE_K = 2

FEATURES = [
    "n_prior",            # nombre de réponses précédentes sur cette notion
    "success_rate",       # taux de réussite lissé (réussites + 1) / (n + 2)
    "recent_success",     # réussite moyenne des 3 dernières réponses (0,5 si aucune)
    "ewma",               # moyenne mobile exponentielle des réussites (0,5 si aucune)
    "last_correct",       # dernière réponse juste ? (0,5 si aucune)
    "rule_mastery",       # règle de la phase 13 : n/(n+2) × EWMA
    "log_user_n_prior",   # log(1 + nombre de réponses précédentes, toutes notions)
    "user_success_rate",  # taux de réussite lissé de l'étudiant, toutes notions
]


def features_from_history(skill_history: list[int], user_history: list[int]) -> dict[str, float]:
    """Variables pour la prochaine réponse (version application).

    skill_history : réponses précédentes sur la notion (1 = juste, 0 = faux), de la plus ancienne à la plus récente.
    user_history  : réponses précédentes de l'étudiant, toutes notions confondues.
    """
    n = len(skill_history)
    if n:
        ewma = float(skill_history[0])
        for x in skill_history[1:]:
            ewma = (1 - EWMA_ALPHA) * ewma + EWMA_ALPHA * x
        recent = sum(skill_history[-3:]) / len(skill_history[-3:])
        last = float(skill_history[-1])
    else:
        ewma = recent = last = 0.5
    rule = (n / (n + CONFIDENCE_K)) * ewma if n else 0.0
    m = len(user_history)
    return {
        "n_prior": float(n),
        "success_rate": (sum(skill_history) + 1) / (n + 2),
        "recent_success": recent,
        "ewma": ewma,
        "last_correct": last,
        "rule_mastery": rule,
        "log_user_n_prior": math.log1p(m),
        "user_success_rate": (sum(user_history) + 1) / (m + 2),
    }


def add_features(df: pd.DataFrame, user: str = "user_id", skill: str = "skill_id",
                 order: str = "order_id", target: str = "correct") -> pd.DataFrame:
    """Ajoute les variables à un tableau d'interactions (version entraînement, vectorisée).

    Chaque ligne = une réponse ; les variables n'utilisent QUE les réponses antérieures
    (décalage d'un pas) : aucune fuite d'information du futur vers le passé.
    """
    df = df.sort_values([user, order]).reset_index(drop=True)
    y = df[target].astype(float)

    g = df.groupby([user, skill], sort=False)[target]
    n = g.cumcount().astype(float)
    prior_sum = g.cumsum().astype(float) - y
    prev = g.shift(1)
    df["n_prior"] = n
    df["success_rate"] = (prior_sum + 1) / (n + 2)
    df["recent_success"] = (
        prev.groupby([df[user], df[skill]]).rolling(3, min_periods=1).mean().reset_index(level=[0, 1], drop=True)
    ).fillna(0.5)
    df["ewma"] = (
        prev.groupby([df[user], df[skill]]).transform(lambda s: s.ewm(alpha=EWMA_ALPHA, adjust=False).mean())
    ).fillna(0.5)
    df["last_correct"] = prev.fillna(0.5).astype(float)
    df["rule_mastery"] = (n / (n + CONFIDENCE_K)) * df["ewma"].where(n > 0, 0.0)

    gu = df.groupby(user, sort=False)[target]
    m = gu.cumcount().astype(float)
    df["log_user_n_prior"] = m.apply(math.log1p)
    df["user_success_rate"] = (gu.cumsum().astype(float) - y + 1) / (m + 2)
    return df
