"""Tests for the team of three. A fake model answers, so nothing is sent to Gemini."""

import asyncio
import json

from google.adk.models import BaseLlm, LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types

from match_predictor.agents.predictor.agent import Prediction
from match_predictor.agents.team import agent as team
from match_predictor.games import recent_games, season_record

PREDICTION = {
    "home_team": "Leeds",
    "away_team": "Everton",
    "reason": "Form.",
    "home_win": 50,
    "draw": 30,
    "away_win": 20,
}


class FakeModel(BaseLlm):
    """Gives one answer, and remembers what it was sent."""

    model: str = "fake"
    answer: dict
    seen: list

    async def generate_content_async(self, llm_request, stream=False):
        self.seen.append("".join(part.text or "" for c in llm_request.contents for part in c.parts))
        text = json.dumps(self.answer)
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def test_each_agent_argues_for_its_own_side():
    for agent, side in ((team.home_agent, "home"), (team.away_agent, "away")):
        assert f"You argue for the {side} team" in agent.instruction
        assert f"case that the {side} team wins" in agent.instruction
        assert agent.tools == [recent_games, season_record] and agent.output_schema is team.Case
    assert team.judge.tools == [] and team.judge.output_schema is Prediction
    assert team.judge.instruction == team.JUDGE_RULES


def test_the_judge_gets_both_cases_and_gives_the_answer(monkeypatch):
    def case(name):
        return {"team": name, "points": [f"{name} are strong."], "weakness": f"{name} are tired."}

    answers = {"home_agent": case("Leeds"), "away_agent": case("Everton"), "judge": PREDICTION}
    models = {name: FakeModel(answer=answer, seen=[]) for name, answer in answers.items()}
    for node in team.root_agent.graph.nodes:
        if node.name in models:
            monkeypatch.setattr(node, "model", models[node.name])

    async def ask():
        runner = InMemoryRunner(agent=team.root_agent, app_name="tests")
        session = await runner.session_service.create_session(app_name="tests", user_id="tests")
        message = types.Content(role="user", parts=[types.Part(text="Leeds vs Everton")])
        answers = []
        async for event in runner.run_async(user_id="tests", session_id=session.id, new_message=message):
            if event.is_final_response() and event.content and event.content.parts:
                answers.append((event.author, event.content.parts[0].text))
        return answers

    answers = asyncio.run(ask())
    assert models["home_agent"].seen == models["away_agent"].seen == ["Leeds vs Everton"]
    [message] = models["judge"].seen
    assert "Leeds are strong." in message and "Everton are tired." in message
    assert answers[-1][0] == "judge" and json.loads(answers[-1][1]) == PREDICTION
