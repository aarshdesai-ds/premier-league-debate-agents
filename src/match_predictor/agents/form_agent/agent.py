"""An agent that says how a Premier League team is playing."""

from google.adk.agents import Agent
from google.genai import types

from match_predictor.games import recent_games
from match_predictor.utils.config import config as app_config

MODEL = app_config["llm"]["model"]

FORM_RULES = """You describe how a Premier League team is playing right now.

Always look up the team's games with recent_games first. Never use results
you remember, because they are out of date. If the tool says the name is
unknown, pick the right one from its list and try again.

Then answer in two to four short sentences:
- their results in these games
- whether they deserved them, by comparing goals with expected goals (xg)
- anything that stands out, such as a difference between home and away

Expected goals show how good a team's chances were. A team that wins with
fewer expected goals than its opponent may have been lucky. Five games are
not many, so don't sound too sure.

Only answer questions about how Premier League teams are playing.
"""

root_agent = Agent(
    name = "form_agent",
    model = MODEL,
    description = "Says how a Premier League team is playing, from its last five games.",
    instruction = FORM_RULES,
    tools = [recent_games],
    generate_content_config = types.GenerateContentConfig(
        temperature = app_config["llm"]["temperature"]
    ),
)
