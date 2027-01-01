"""Tests for predicting games from code. A fake model answers."""

import asyncio
import json

import pytest
from google.adk.models import BaseLlm, LlmResponse
from google.genai import types

from match_predictor import predict

PREDICTION = {
    "home_team": "Leeds",
    "away_team": "Everton",
    "reason": "Form.",
    "home_win": 50,
    "draw": 30,
    "away_win": 20,
}
CASE = {"team": "Leeds", "points": ["They won."], "weakness": "Tired."}


class FakeModel(BaseLlm):
    model: str = "fake"
    answer: str

    async def generate_content_async(self, llm_request, stream=False):
        usage = types.GenerateContentResponseUsageMetadata(prompt_token_count=10, total_token_count=15)
        content = types.Content(role="model", parts=[types.Part(text=self.answer)])
        yield LlmResponse(content=content, usage_metadata=usage)


@pytest.fixture
def fake_models(monkeypatch):
    """Give every agent a fake model. Call it with the last agent's answer."""

    def use(last):
        monkeypatch.setattr(predict.predictor, "model", FakeModel(answer=last))
        for node in predict.team.graph.nodes:
            if hasattr(node, "model"):
                answer = last if node.name == "judge" else json.dumps(CASE)
                monkeypatch.setattr(node, "model", FakeModel(answer=answer))

    return use


def test_both_versions_give_a_prediction(fake_models):
    fake_models(json.dumps(PREDICTION))
    one = asyncio.run(predict.ask(predict.predictor, "Leeds vs Everton"))
    three = asyncio.run(predict.ask(predict.team, "Leeds vs Everton"))
    assert one["prediction"] == three["prediction"] == PREDICTION
    assert one["error"] is None and three["error"] is None
    assert (one["input_tokens"], one["output_tokens"]) == (10, 5)
    assert (three["input_tokens"], three["output_tokens"]) == (30, 15)


def test_a_bad_answer_is_reported_and_not_raised(fake_models):
    fake_models("not a prediction")
    for agent in (predict.predictor, predict.team):
        result = asyncio.run(predict.ask(agent, "Leeds vs Everton"))
        assert result["prediction"] is None and result["error"]


GAMES = [
    {"kickoff": "2027-01-01T20:00:00+00:00", "home": "Leeds", "away": "Everton"},
    {"kickoff": "2027-01-02T15:00:00+00:00", "home": "Arsenal", "away": "Ipswich"},
]


def test_a_round_saves_every_game_once_and_fills_in_failures(monkeypatch, tmp_path):
    asked = []
    failing = {("team", "Arsenal vs Ipswich")}

    async def ask(agent, message):
        asked.append((agent.name, message))
        await asyncio.sleep(0.01)
        failed = (agent.name, message) in failing
        return {"prediction": None if failed else PREDICTION, "error": "Busy." if failed else None}

    monkeypatch.setattr(predict, "ask", ask)
    path = tmp_path / "data" / "predictions.jsonl"

    def run():
        asked.clear()
        asyncio.run(predict.predict_round(GAMES, path))
        return sorted(asked)

    def saved():
        lines = path.read_text(encoding="utf-8").split("\n")
        return [json.loads(line) for line in lines if line]

    assert len(run()) == 4 and len(saved()) == 3
    failing.clear()
    assert run() == [("team", "Arsenal vs Ipswich")]
    assert run() == []
    assert len(saved()) == 4
    assert {(row["version"], row["home"]) for row in saved()} == {
        ("predictor", "Leeds"),
        ("team", "Leeds"),
        ("predictor", "Arsenal"),
        ("team", "Arsenal"),
    }
    assert all(row["prediction"] == PREDICTION and row["kickoff"] and row["saved_at"] for row in saved())
