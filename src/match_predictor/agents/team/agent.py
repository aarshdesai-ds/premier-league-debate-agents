"""A team that predicts a game: one agent for each side, and a judge."""

from google.adk import Agent, Workflow
from google.adk.workflow import JoinNode
from google.genai import types
from pydantic import BaseModel, Field

from match_predictor.agents.form_agent.agent import MODEL
from match_predictor.agents.predictor.agent import Prediction
from match_predictor.games import recent_games, season_record
from match_predictor.utils.config import config as app_config


class Case(BaseModel):
    """The case for one team."""

    team: str = Field(description="The team you argue for, spelled as in the tool's answer.")
    points: list[str] = Field(description="Two to four reasons it can win, each with numbers from the games.")
    weakness: str = Field(description="The strongest reason it might not win, with numbers.")


CASE_RULES = """You argue for the {side} team in a Premier League game. In the message,
the first team plays at home and the second plays away.

1. Look up both teams with recent_games and season_record. Never use results
   you remember, because they are out of date. If a name is unknown, pick the
   right one from the tool's list and try again. The season record covers
   many more games, so it says more than the last five.
2. Make the strongest honest case that the {side} team wins. Use its
   strengths and the other team's problems.
3. Name its biggest weakness too. The judge needs to know it.

Every point needs numbers from the tools. Expected goals (xg) say more about
how well a team is playing than the score does.
"""

JUDGE_RULES = """You decide how a Premier League game is likely to end. You get two cases,
one from an agent that argues for the home team and one from an agent that
argues for the away team. Each one is trying to win, so neither is the
whole story.

1. Compare the evidence, not how convincing it sounds. Having more points
   is not better.
2. Take each team's weakness seriously, because its own agent admitted it.
3. Give the chance of a home win, a draw and an away win. The three must
   add up to 100. If the cases are about equally strong, a draw is more
   likely.

This season, about 42 percent of games were home wins, 30 percent draws and
28 percent away wins. Start from those numbers, and move away from them only
as far as the evidence allows. Soccer is hard to predict, so a chance above
70 percent should be rare.
"""

SETTINGS = types.GenerateContentConfig(
    temperature = app_config["llm"]["temperature"]
)

home_agent = Agent(
    name = "home_agent",
    model = MODEL,
    description = "Argues for the home team.",
    instruction = CASE_RULES.format(side = "home"),
    tools = [recent_games, season_record],
    output_schema = Case,
    generate_content_config = SETTINGS,
)

away_agent = Agent(
    name = "away_agent",
    model = MODEL,
    description = "Argues for the away team.",
    instruction = CASE_RULES.format(side="away"),
    tools = [recent_games, season_record],
    output_schema = Case,
    generate_content_config = SETTINGS,
)

judge = Agent(
    name = "judge",
    model = MODEL,
    description = "Weighs both cases and predicts the result.",
    instruction = JUDGE_RULES,
    output_schema = Prediction,
    generate_content_config = SETTINGS,
)

join_cases = JoinNode(name = "join_cases")

root_agent = Workflow(
    name = "team",
    edges = [
        ("START", home_agent, join_cases),
        ("START", away_agent, join_cases),
        (join_cases, judge)
    ]
)
