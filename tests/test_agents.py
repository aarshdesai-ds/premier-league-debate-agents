"""Tests for how the agents are set up. No model is called."""

import pytest
from pydantic import ValidationError

from match_predictor.agents.form_agent.agent import FORM_RULES, root_agent
from match_predictor.agents.predictor import agent as predictor
from match_predictor.games import recent_games, season_record


def test_the_form_agent_has_its_rules_and_its_tool():
    assert root_agent.instruction == FORM_RULES
    assert root_agent.tools == [recent_games]
    assert root_agent.generate_content_config.temperature == 0


def test_the_predictor_gives_three_chances_between_0_and_100():
    assert predictor.root_agent.instruction == predictor.PREDICT_RULES
    assert predictor.root_agent.tools == [recent_games, season_record]
    assert predictor.root_agent.output_schema is predictor.Prediction
    assert predictor.root_agent.generate_content_config.temperature == 0
    answer = {"home_team": "Leeds", "away_team": "Everton", "reason": "Form.", "draw": 30, "away_win": 20}
    predictor.Prediction(**answer, home_win=50)
    with pytest.raises(ValidationError):
        predictor.Prediction(**answer, home_win=101)
