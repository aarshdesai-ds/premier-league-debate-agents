"""Score the saved predictions against the real results."""

RESULTS = ("home_win", "draw", "away_win")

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

if __name__ == "__main__":
    print(result_of({"home_goals": 2, "away_goals": 1}), result_of({"home_goals": 0, "away_goals": 0}))
    one = {"home_win": 55, "draw": 26, "away_win": 19}
    team = {"home_win": 49, "draw": 28, "away_win": 23}
    for result in RESULTS:
        print(result, brier_score(one, result), brier_score(team, result))