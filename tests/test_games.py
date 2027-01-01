"""Tests for the season's games. Nothing is downloaded."""

from datetime import datetime

import httpx
import pytest

from match_predictor import games

PAGE = """Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,FTR,HxG,AxG
E0,21/08/2026,20:00,Arsenal,Coventry,3,0,H,1.88,0.2
E0,05/09/2026,15:00,Hull,Arsenal,1,1,D,0.5,2.1
,,,,,,,,,
"""


def answer_with(monkeypatch, status, text=""):
    """Make the website answer with this page."""
    getattr(games.load_games, "cache_clear", lambda: None)()
    response = httpx.Response(
        status, content=text.encode("utf-8-sig"), request=httpx.Request("GET", games.RESULTS_URL)
    )
    monkeypatch.setattr(games.httpx, "get", lambda *args, **kwargs: response)


def test_games_are_read_and_empty_rows_skipped(monkeypatch):
    answer_with(monkeypatch, 200, PAGE)
    found = games.load_games()
    assert [game["date"] for game in found] == ["2026-08-21", "2026-09-05"]
    assert found[1] == {
        "date": "2026-09-05",
        "home": "Hull",
        "away": "Arsenal",
        "home_goals": 1,
        "away_goals": 1,
        "home_xg": 0.5,
        "away_xg": 2.1,
    }


def test_a_broken_website_raises_an_error(monkeypatch):
    answer_with(monkeypatch, 503)
    with pytest.raises(httpx.HTTPError):
        games.load_games()


def played(day, home, away, home_goals, away_goals):
    return {
        "date": f"2026-09-{day:02}",
        "home": home,
        "away": away,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "home_xg": 1.5,
        "away_xg": 0.5,
    }


SEASON = [
    played(1, "Man City", "Hull", 1, 0),
    played(2, "Hull", "Man City", 2, 2),
    played(3, "Leeds", "Hull", 5, 5),
    played(4, "Leeds", "Man City", 0, 3),
    played(5, "Man City", "Leeds", 0, 1),
    played(6, "Man City", "Hull", 4, 0),
    played(7, "Hull", "Man City", 1, 0),
]


def test_recent_games_are_the_last_five_from_the_teams_side(monkeypatch):
    monkeypatch.setattr(games, "load_games", lambda: SEASON)
    answer = games.recent_games(" MAN city ")
    assert answer["status"] == "success" and answer["team"] == "Man City"
    assert [(g["date"][-1], g["venue"], g["result"]) for g in answer["games"]] == [
        ("2", "away", "draw"),
        ("4", "away", "win"),
        ("5", "home", "loss"),
        ("6", "home", "win"),
        ("7", "away", "loss"),
    ]
    assert answer["games"][1] == {
        "date": "2026-09-04",
        "opponent": "Leeds",
        "venue": "away",
        "goals_for": 3,
        "goals_against": 0,
        "xg_for": 0.5,
        "xg_against": 1.5,
        "result": "win",
    }


def test_an_unknown_team_gets_the_names_that_work(monkeypatch):
    monkeypatch.setattr(games, "load_games", lambda: SEASON)
    answer = games.recent_games("Manchester City")
    assert answer["status"] == "error"
    assert answer["teams"] == ["Hull", "Leeds", "Man City"]


def test_only_premier_league_games_that_have_not_started_are_listed(monkeypatch):
    now = datetime(2026, 8, 22, 15, 0, tzinfo=games.UK)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    page = """Div,Date,Time,HomeTeam,AwayTeam
E0,22/08/2026,12:30,Hull,Leeds
E0,22/08/2026,15:00,Everton,Fulham
E1,22/08/2026,17:30,Derby,Stoke
E0,22/08/2026,15:30,Arsenal,Chelsea
"""
    answer_with(monkeypatch, 200, page)
    monkeypatch.setattr(games, "datetime", Clock)
    assert games.upcoming_games() == [
        {"kickoff": "2026-08-22T15:30:00+01:00", "home": "Arsenal", "away": "Chelsea"}
    ]


def test_all_games_has_the_whole_season(monkeypatch):
    monkeypatch.setattr(games, "load_games", lambda: SEASON)
    answer = games.all_games(" MAN city ")
    assert answer["status"] == "success" and answer["team"] == "Man City"
    assert [game["date"][-1] for game in answer["games"]] == ["1", "2", "4", "5", "6", "7"]
    assert games.all_games("Manchester City")["teams"] == ["Hull", "Leeds", "Man City"]


def test_a_record_counts_results_and_averages_expected_goals():
    def game(result, xg_for, xg_against):
        return {"result": result, "xg_for": xg_for, "xg_against": xg_against}

    played = [game("win", 2.0, 0.5), game("draw", 1.0, 1.0), game("win", 2.0, 0.5), game("loss", 0.0, 3.0)]
    assert games.record(played) == {
        "games": 4,
        "wins": 2,
        "draws": 1,
        "losses": 1,
        "average_xg_for": 1.25,
        "average_xg_against": 1.25,
    }
    assert games.record([]) == {"games": 0}


def test_a_season_record_keeps_home_and_away_apart(monkeypatch):
    monkeypatch.setattr(games, "load_games", lambda: SEASON)
    answer = games.season_record(" MAN city ")
    assert answer["status"] == "success" and answer["team"] == "Man City"
    counts = [
        [answer[venue][name] for name in ("games", "wins", "draws", "losses")] for venue in ("home", "away")
    ]
    assert counts == [[3, 2, 0, 1], [3, 1, 1, 1]]
    assert answer["home"]["average_xg_for"] == 1.5 and answer["away"]["average_xg_for"] == 0.5
    assert games.season_record("Manchester City")["teams"] == ["Hull", "Leeds", "Man City"]
