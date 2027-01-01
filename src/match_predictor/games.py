"""The season's games, from football-data.co.uk."""

import csv
import io
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
from cachetools.func import ttl_cache

from match_predictor.utils.config import config as app_config

RESULTS_URL = "https://www.football-data.co.uk/mmz4281/2627/E0.csv"
RECENT = 5
FIXTURES_URL = "https://www.football-data.co.uk/fixtures.csv"
LEAGUE = "E0"
UK = ZoneInfo("Europe/London")


@ttl_cache(ttl=app_config["data"]["cache_seconds"])
def load_games():
    """Get every game played this season.

    Returns:
        A list of dicts, oldest first, with the date, both teams, their
        goals and their expected goals (xg).

    Raises:
        httpx.HTTPError: If the website can't be reached.
    """
    response = httpx.get(RESULTS_URL, timeout=app_config["data"]["timeout_seconds"], follow_redirects=True)
    response.raise_for_status()
    text = response.content.decode("utf-8-sig")
    games = []
    for row in csv.DictReader(io.StringIO(text)):
        if not row["HomeTeam"]:
            continue
        games.append(
            {
                "date": datetime.strptime(row["Date"], "%d/%m/%Y").strftime("%Y-%m-%d"),
                "home": row["HomeTeam"],
                "away": row["AwayTeam"],
                "home_goals": int(row["FTHG"]),
                "away_goals": int(row["FTAG"]),
                "home_xg": float(row["HxG"]),
                "away_xg": float(row["AxG"]),
            }
        )
    return games


def team_view(game, team):
    """Describe a game from one team's side.

    Args:
        game: A game from load_games.
        team: One of its two teams.

    Returns:
        A dict with the date, opponent, venue, goals and expected goals
        for and against, and the result: win, draw or loss.
    """
    if game["home"] == team:
        venue = "home"
        other = "away"
    else:
        venue = "away"
        other = "home"
    goals_for = game[f"{venue}_goals"]
    goals_against = game[f"{other}_goals"]
    if goals_for == goals_against:
        result = "draw"
    elif goals_for > goals_against:
        result = "win"
    else:
        result = "loss"
    return {
        "date": game["date"],
        "opponent": game[other],
        "venue": venue,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "xg_for": game[f"{venue}_xg"],
        "xg_against": game[f"{other}_xg"],
        "result": result,
    }


def all_games(team: str) -> dict:
    """Get every game a team has played this season, from its own side.

    Args:
        team: The team's name, as a person or a model wrote it.

    Returns:
        A dict with the team's real name and its games, oldest first. For
        an unknown name, an error with the names that work.
    """
    games = load_games()
    names = {g["home"].lower(): g["home"] for g in games}
    team = team.strip().lower()
    name = names.get(team)
    if name is None:
        return {
            "status": "error",
            "message": f"There is no team called {team}. Use a name from the list.",
            "teams": sorted(names.values()),
        }
    played = [team_view(game, name) for game in games if game["home"] == name or game["away"] == name]
    return {"status": "success", "team": name, "games": played}


def recent_games(team: str) -> dict:
    """Get a Premier League team's last five games.

    Args:
        team: The team's name, such as Arsenal or Man City.

    Returns:
        The games, oldest first, with the score, expected goals (xg) and
        result from the team's side. For an unknown name, an error with
        the names that work.
    """
    found = all_games(team)
    if found["status"] == "error":
        return found
    return {"status": "success", "team": found["team"], "games": found["games"][-RECENT:]}


def record(played):
    """Sum up a list of games.

    Args:
        played: Games from all_games.

    Returns:
        How many games there were, the wins, draws and losses, and the
        average expected goals (xg) for and against.
    """
    if not played:
        return {"games": 0}
    results = [game["result"] for game in played]
    return {
        "games": len(played),
        "wins": results.count("win"),
        "draws": results.count("draw"),
        "losses": results.count("loss"),
        "average_xg_for": round(sum(game["xg_for"] for game in played) / len(played), 2),
        "average_xg_against": round(sum(game["xg_against"] for game in played) / len(played), 2),
    }


def season_record(team: str) -> dict:
    """Get a Premier League team's record this season, at home and away.

    Args:
        team: The team's name, such as Arsenal or Man City.

    Returns:
        For home and away games separately: the wins, draws and losses,
        and the average expected goals (xg) for and against. For an
        unknown name, an error with the names that work.
    """
    found = all_games(team)
    if found["status"] == "error":
        return found
    home = [game for game in found["games"] if game["venue"] == "home"]
    away = [game for game in found["games"] if game["venue"] == "away"]
    return {"status": "success", "team": found["team"], "home": record(home), "away": record(away)}


def upcoming_games():
    """Get the Premier League games that haven't started yet.

    Returns:
        A list of dicts with the kickoff time and both teams.

    Raises:
        httpx.HTTPError: If the website can't be reached.
    """
    response = httpx.get(FIXTURES_URL, timeout=app_config["data"]["timeout_seconds"], follow_redirects=True)
    response.raise_for_status()
    text = response.content.decode("utf-8-sig")
    games = []
    for row in csv.DictReader(io.StringIO(text)):
        if row["Div"] != LEAGUE:
            continue
        kickoff = datetime.strptime(f"{row['Date']} {row['Time']}", "%d/%m/%Y %H:%M").replace(tzinfo=UK)
        if kickoff <= datetime.now(UK):
            continue
        games.append({"kickoff": kickoff.isoformat(), "home": row["HomeTeam"], "away": row["AwayTeam"]})
    return games


if __name__ == "__main__":
    result = season_record(" everton ")
    print(result["team"])
    print(result["home"])
    print(result["away"])
    print(season_record("Spurs")["status"])
