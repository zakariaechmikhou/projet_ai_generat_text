"""Tests des métriques de recherche (valeurs calculées à la main)."""

import math

import pytest

from app.ai.evaluation.retrieval_metrics import (
    dedupe,
    evaluate,
    hit_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)

RANKED = ["a", "b", "c", "d", "e"]


def test_dedupe_keeps_first_rank():
    assert dedupe(["a", "b", "a", "c", "b"]) == ["a", "b", "c"]


def test_precision_recall_hit():
    rel = {"b", "z"}
    assert precision_at_k(RANKED, rel, 3) == pytest.approx(1 / 3)
    assert recall_at_k(RANKED, rel, 3) == 0.5          # 1 des 2 sections pertinentes retrouvée
    assert hit_at_k(RANKED, rel, 1) == 0 and hit_at_k(RANKED, rel, 2) == 1


def test_reciprocal_rank():
    assert reciprocal_rank(RANKED, {"c"}) == pytest.approx(1 / 3)
    assert reciprocal_rank(RANKED, {"z"}) == 0


def test_ndcg():
    assert ndcg_at_k(RANKED, {"a"}, 5) == 1.0                                     # en tête : parfait
    assert ndcg_at_k(RANKED, {"b"}, 5) == pytest.approx(1 / math.log2(3))         # 2e rang
    assert ndcg_at_k(RANKED, {"b", "a"}, 5) == 1.0                                # deux pertinents en tête
    assert ndcg_at_k(RANKED, {"z"}, 5) == 0


def test_evaluate_averages_and_dedupes():
    runs = [(["a", "a", "b"], {"b"}), (["c"], {"c"})]
    r = evaluate(runs, ks=(1,))
    assert r["Hit@1"] == 0.5 and r["MRR"] == pytest.approx((0.5 + 1) / 2)       # « a » doublon ne compte qu'une fois
