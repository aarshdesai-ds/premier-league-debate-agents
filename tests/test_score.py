"""Tests for scoring predictions."""

import pytest

from match_predictor.score import brier_score, result_of


@pytest.mark.parametrize("home, away, result", [(2, 1, "home_win"), (0, 0, "draw"), (1, 3, "away_win")])
def test_a_score_becomes_a_result(home, away, result):
    assert result_of({"home_goals": home, "away_goals": away}) == result


@pytest.mark.parametrize("result, score", [("home_win", 0.306), ("draw", 0.886), ("away_win", 1.026)])
def test_brier_score(result, score):
    chances = {"home_team": "Leeds", "reason": "Form.", "home_win": 55, "draw": 26, "away_win": 19}
    assert brier_score(chances, result) == score


def test_the_best_and_worst_scores():
    sure = {"home_win": 100, "draw": 0, "away_win": 0}
    assert brier_score(sure, "home_win") == 0 and brier_score(sure, "away_win") == 2
