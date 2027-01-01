"""Tests for scoring predictions."""

import json

import pytest

from match_predictor.score import brier_score, result_of, score_round, summarize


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


def saved(version, home, away, saved_at="2027-01-01T01:00:00+00:00"):
    chances = {"home_win": 50, "draw": 30, "away_win": 20}
    return {
        "version": version,
        "kickoff": "2027-01-01T20:00:00+00:00",
        "home": home,
        "away": away,
        "saved_at": saved_at,
        "prediction": chances,
    }


def test_only_finished_games_predicted_before_kickoff_are_scored(tmp_path):
    lines = [
        saved("predictor", "Leeds", "Everton"),
        saved("team", "Leeds", "Everton"),
        saved("predictor", "Everton", "Leeds"),
        saved("predictor", "Hull", "Fulham"),
        saved("team", "Hull", "Fulham", saved_at="2027-01-01T20:00:00+00:00"),
    ]
    path = tmp_path / "predictions.jsonl"
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    games = [
        {"home": "Leeds", "away": "Everton", "home_goals": 2, "away_goals": 1},
        {"home": "Hull", "away": "Fulham", "home_goals": 0, "away_goals": 1},
    ]
    leeds = {
        "home": "Leeds",
        "away": "Everton",
        "result": "home_win",
        "score": 0.38,
        "guess": 0.505,
        "right": True,
    }
    hull = {
        "home": "Hull",
        "away": "Fulham",
        "result": "away_win",
        "score": 0.98,
        "guess": 0.785,
        "right": False,
    }
    assert score_round(path, games) == [
        {"version": "predictor", **leeds},
        {"version": "team", **leeds},
        {"version": "predictor", **hull},
    ]


def test_each_version_gets_its_own_averages():
    rows = [
        {"version": "predictor", "score": 0.3, "guess": 0.5, "right": True},
        {"version": "predictor", "score": 1.0, "guess": 0.7, "right": False},
        {"version": "team", "score": 0.4, "guess": 0.5, "right": True},
    ]
    one = {"games": 2, "right": 1, "score": 0.65, "guess": 0.6}
    three = {"games": 1, "right": 1, "score": 0.4, "guess": 0.5}
    assert summarize(rows) == {"predictor": one, "team": three}
    assert summarize(rows[:2]) == {"predictor": one}
    assert summarize([]) == {}
