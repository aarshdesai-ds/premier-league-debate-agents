"""Score the saved predictions against the real results."""
import json
from datetime import datetime

from match_predictor.games import load_games
from match_predictor.predict import PREDICTIONS_FILE

RESULTS = ("home_win", "draw", "away_win")
GUESS = {"home_win": 42, "draw": 30, "away_win": 28}

def result_of(game):
    """Say how a game ended.

    Args:
        game: A game from load_games.

    Returns:
        "home_win", "draw" or "away_win".
    """
    if game['home_goals'] > game['away_goals']:
        return "home_win"
    elif game['home_goals'] == game['away_goals']:
        return "draw"
    return "away_win"

def brier_score(chances, result):
    """Measure how far a prediction was from the result.

    Args:
        chances: A prediction, with the chance of each result in percent.
        result: How the game ended, from result_of.

    Returns:
        The Brier score: 0 is perfect and 2 is the worst.
    """
    total = 0
    for name in RESULTS:
        chance = chances[name] / 100
        happened = 1 if name == result else 0
        total += (chance - happened)**2
    return round(total, 3)

def score_round(path, games):
    """Score every saved prediction whose game is over.

    A prediction saved after kickoff is left out.

    Args:
        path: The saved predictions, from predict_round.
        games: The season's games, from load_games.

    Returns:
        A list of dicts with the version, both teams, the result, the
        prediction's score, the score of a simple guess, and whether the
        favorite was right.
    """
    results = {(game['home'], game['away']) : result_of(game) for game in games}
    rows = []
    for line in path.read_text(encoding="utf-8").split("\n"):
        if line.strip():
            saved = json.loads(line)
            result = results.get((saved['home'], saved['away']))
            if result is None:
                continue
            if datetime.fromisoformat(saved["saved_at"]) >= datetime.fromisoformat(saved["kickoff"]):
                continue
            chances = saved['prediction']
            favorite = max(RESULTS, key=chances.get)
            rows.append({
                "version": saved["version"],
                "home": saved["home"],
                "away": saved["away"],
                "result": result,
                "score": brier_score(chances, result),
                "guess": brier_score(GUESS, result),
                "right": favorite == result,
            })
    return rows

if __name__ == "__main__":
    print(score_round(PREDICTIONS_FILE, load_games()))
    made_up = [{"home": "Leeds", "away": "Everton", "home_goals": 2, "away_goals": 1}]
    for row in score_round(PREDICTIONS_FILE, made_up):
        print(row["version"], row["result"], row["score"], row["guess"], row["right"])