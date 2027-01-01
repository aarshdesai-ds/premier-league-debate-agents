"""One agent that predicts a Premier League game by itself."""

from google.adk.agents import Agent
from google.genai import types
from pydantic import BaseModel, Field

from match_predictor.agents.form_agent.agent import MODEL
from match_predictor.games import recent_games, season_record
from match_predictor.utils.config import config as app_config


class Prediction(BaseModel):
    """The chance of each result in a game."""

    home_team: str = Field(description="The home team, spelled as in the tool's answer.")
    away_team: str = Field(description="The away team, spelled as in the tool's answer.")
    reason: str = Field(description="Two or three sentences on what decided it.")
    home_win: int = Field(ge=0, le=100, description="Chance of a home win, in percent.")
    draw: int = Field(ge=0, le=100, description="Chance of a draw, in percent.")
    away_win: int = Field(ge=0, le=100, description="Chance of an away win, in percent.")


PREDICT_RULES = """You predict Premier League games. The first team in the message plays at
home, and the second plays away.

1. Look up both teams with recent_games and season_record. Never use results
   you remember, because they are out of date. If a name is unknown, pick the
   right one from the tool's list and try again.
2. Compare them. The home team's record at home and the away team's record
   away matter most, because they cover the whole season. The last five games
   show whether something has changed. Expected goals (xg) say more about how
   well a team is playing than the score does. Also look at how strong their
   recent opponents were.
3. Give the chance of a home win, a draw and an away win. The three must
   add up to 100.

This season, about 42 percent of games were home wins, 30 percent draws and
28 percent away wins. Start from those numbers, and move away from them only
as far as the evidence allows. Soccer is hard to predict, so a chance above
70 percent should be rare.
"""

root_agent = Agent(
    name = "predictor",
    model = MODEL,
    description = "Predicts the result of a Premier League game.",
    instruction = PREDICT_RULES,
    tools = [recent_games, season_record],
    output_schema = Prediction,
    generate_content_config = types.GenerateContentConfig(
        temperature = app_config["llm"]["temperature"]
    ),
)
