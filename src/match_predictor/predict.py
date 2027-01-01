"""Predict the next round of games with both versions, before they start."""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from match_predictor.agents.predictor.agent import Prediction
from match_predictor.agents.predictor.agent import root_agent as predictor
from match_predictor.agents.team.agent import root_agent as team
from match_predictor.games import UK, upcoming_games
from match_predictor.utils.config import config as app_config

APP_NAME = "match_predictor"
USER_ID = "predictions"
PROJECT_DIR = Path(__file__).resolve().parents[2]
VERSIONS = (predictor, team)
AT_ONCE = app_config["predict"]["at_once"]
FIRST_FILE = PROJECT_DIR / "data" / "predictions.jsonl"
PREDICTIONS_FILE = PROJECT_DIR / "data" / "predictions_season.jsonl"


async def ask(agent, message):
    """Ask one version to predict a game.

    A failure is reported, not raised, so one game can't stop a round.

    Args:
        agent: The single agent or the team.
        message: The game, such as "Leeds vs Everton".

    Returns:
        A dict with the "prediction" as a dict, or None if it failed,
        the "error" or None, "input_tokens", "output_tokens" and
        "seconds".
    """
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(app_name=APP_NAME, user_id=USER_ID)
    content = types.Content(role="user", parts=[types.Part(text=message)])
    answer = None
    error = None
    text = None
    input_tokens = 0
    output_tokens = 0
    start = time.perf_counter()
    try:
        async for event in runner.run_async(user_id=USER_ID, session_id=session.id, new_message=content):
            if event.usage_metadata:
                prompt_tokens = event.usage_metadata.prompt_token_count or 0
                input_tokens += prompt_tokens
                output_tokens += (event.usage_metadata.total_token_count or 0) - prompt_tokens
            if event.error_code:
                error = f"{event.error_code}: {event.error_message}"
            if event.is_final_response() and event.content and event.content.parts:
                pieces = "".join(part.text for part in event.content.parts if part.text and not part.thought)
                if pieces:
                    text = pieces
        answer = Prediction.model_validate_json(text).model_dump()
    except Exception as e:
        error = error or f"{type(e).__name__}: {e}"
    return {
        "prediction": answer,
        "error": error,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "seconds": round(time.perf_counter() - start, 1),
    }


async def predict_round(games, path):
    """Ask both versions about every game and save their predictions.

    A prediction that is already saved is never made again, and a failed
    one is not saved, so running this again fills in what is missing.

    Args:
        games: The games, from upcoming_games.
        path: The file to save to, with one prediction on each line.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.strip():
                saved = json.loads(line)
                done.add((saved["version"], saved["home"], saved["away"]))

    limit = asyncio.Semaphore(AT_ONCE)

    async def ask_one(agent, game):
        async with limit:
            result = await ask(agent, f"{game['home']} vs {game['away']}")
        if result["prediction"] is None:
            print(agent.name, game["home"], "vs", game["away"], "FAILED", result["error"])
            return
        saved = {"version": agent.name, **game, "saved_at": datetime.now(UK).isoformat(), **result}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(saved, ensure_ascii=False) + "\n")
        chances = result["prediction"]
        print(
            agent.name,
            game["home"],
            "vs",
            game["away"],
            chances["home_win"],
            chances["draw"],
            chances["away_win"],
        )

    waiting = [
        ask_one(agent, game)
        for game in games
        for agent in VERSIONS
        if (agent.name, game["home"], game["away"]) not in done
    ]
    await asyncio.gather(*waiting)


if __name__ == "__main__":
    load_dotenv(PROJECT_DIR / ".env")
    asyncio.run(predict_round(upcoming_games(), PREDICTIONS_FILE))
