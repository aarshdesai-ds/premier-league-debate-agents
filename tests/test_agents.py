"""Tests for how the agents are set up. No model is called."""

from match_predictor.agents.form_agent.agent import FORM_RULES, root_agent
from match_predictor.games import recent_games


def test_the_form_agent_has_its_rules_and_its_tool():
    assert root_agent.instruction == FORM_RULES
    assert root_agent.tools == [recent_games]
    assert root_agent.generate_content_config.temperature == 0
