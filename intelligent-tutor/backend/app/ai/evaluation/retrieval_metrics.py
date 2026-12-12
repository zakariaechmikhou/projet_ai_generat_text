"""Métriques d'évaluation de la recherche (RAG), au niveau des SECTIONS du cours.

Un passage retrouvé est « pertinent » s'il appartient à une section annotée comme répondant à
la question. Plusieurs chunks d'une même section ne comptent qu'une fois (on garde le 1er rang).

- Precision@k : part des k premières sections qui sont pertinentes.
- Recall@k    : part des sections pertinentes retrouvées dans les k premières.
- Hit@k       : 1 si au moins une section pertinente est dans les k premières.
- MRR         : moyenne de 1 / rang de la première section pertinente (0 si absente).
- nDCG@k      : gain cumulé actualisé normalisé (un résultat pertinent en tête compte plus).
"""

import math


def dedupe(ranked: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for key in ranked:
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return sum(r in relevant for r in ranked[:k]) / k


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return sum(r in relevant for r in ranked[:k]) / len(relevant)


def hit_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    return float(any(r in relevant for r in ranked[:k]))


def reciprocal_rank(ranked: list[str], relevant: set[str]) -> float:
    return next((1 / i for i, r in enumerate(ranked, start=1) if r in relevant), 0.0)


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    dcg = sum(1 / math.log2(i + 1) for i, r in enumerate(ranked[:k], start=1) if r in relevant)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(relevant), k) + 1))
    return dcg / ideal if ideal else 0.0


def evaluate(runs: list[tuple[list[str], set[str]]], ks: tuple[int, ...] = (1, 3, 5)) -> dict[str, float]:
    """Moyenne des métriques sur toutes les questions. runs = [(sections classées, sections pertinentes)]."""
    out: dict[str, float] = {}
    n = len(runs)
    for k in ks:
        out[f"P@{k}"] = sum(precision_at_k(dedupe(r), rel, k) for r, rel in runs) / n
        out[f"R@{k}"] = sum(recall_at_k(dedupe(r), rel, k) for r, rel in runs) / n
        out[f"Hit@{k}"] = sum(hit_at_k(dedupe(r), rel, k) for r, rel in runs) / n
    out["MRR"] = sum(reciprocal_rank(dedupe(r), rel) for r, rel in runs) / n
    out["nDCG@5"] = sum(ndcg_at_k(dedupe(r), rel, 5) for r, rel in runs) / n
    return {k: round(v, 4) for k, v in out.items()}
