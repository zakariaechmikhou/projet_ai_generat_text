"""Tests des mesures d'accord correcteur humain / LLM (valeurs calculées à la main)."""

import pytest

from scripts.ml.eval_grading import compare_scores, pearson, ranks


def test_ranks_handles_ties():
    assert ranks([3, 1, 3, 2]) == [3.5, 1, 3.5, 2]


def test_pearson_perfect_and_inverse():
    assert pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1)
    assert pearson([1, 2, 3], [3, 2, 1]) == pytest.approx(-1)


def test_compare_scores():
    r = compare_scores(human=[2, 1, 0], llm=[2, 1.5, 1], max_points=[2, 2, 2])
    assert r["mae_points"] == pytest.approx(0.5)                      # (0 + 0.5 + 1) / 3
    assert r["rmse_points"] == pytest.approx(round((1.25 / 3) ** 0.5, 3))
    assert r["bias_points"] == pytest.approx(0.5)                     # le LLM note plus haut
    assert r["exact_agreement"] == pytest.approx(round(1 / 3, 3))
    assert r["within_half_point"] == pytest.approx(round(2 / 3, 3))
    assert r["spearman"] == pytest.approx(1)                          # même ordre des copies
