"""The season's games, from football-data.co.uk."""

import csv
import io
from datetime import datetime

import httpx

RESULTS_URL = "https://www.football-data.co.uk/mmz4281/2627/E0.csv"

def load_games():
    """Get every game played this season.

    Returns:
        A list of dicts, oldest first, with the date, both teams, their
        goals and their expected goals (xg).

    Raises:
        httpx.HTTPError: If the website can't be reached.
    """
    response = httpx.get(RESULTS_URL, timeout=20, follow_redirects=True)
    response.raise_for_status()
    text = response.content.decode("utf-8-sig")
    games = []
    for row in csv.DictReader(io.StringIO(text)):
        if not row['HomeTeam']:
            continue
        games.append({
            "date": datetime.strptime(row["Date"], "%d/%m/%Y").strftime("%Y-%m-%d"),
            "home": row["HomeTeam"],
            "away": row["AwayTeam"],
            "home_goals": int(row["FTHG"]),
            "away_goals": int(row["FTAG"]),
            "home_xg": float(row["HxG"]),
            "away_xg": float(row["AxG"]),
        })
    return games

if __name__ == "__main__":
    games = load_games()
    print(len(games))
    print(games[0])