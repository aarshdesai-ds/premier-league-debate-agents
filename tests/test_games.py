"""Tests for the season's games. Nothing is downloaded."""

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
