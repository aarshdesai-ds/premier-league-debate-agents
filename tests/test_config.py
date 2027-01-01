"""config.yaml holds the model settings, the timeouts and the cache time; the code reads them from there."""

from match_predictor import games, predict, score
from match_predictor.agents.form_agent.agent import MODEL
from match_predictor.agents.form_agent.agent import root_agent as form_agent
from match_predictor.agents.predictor.agent import root_agent as predictor
from match_predictor.agents.team.agent import away_agent, home_agent, judge
from match_predictor.utils.config import CONFIG_PATH, config, load_config

AGENTS = (form_agent, predictor, home_agent, away_agent, judge)


def test_config_file_is_at_the_project_root():
    assert CONFIG_PATH.name == "config.yaml"
    assert (CONFIG_PATH.parent / "pyproject.toml").exists()
    assert load_config() == config


def test_values_are_the_ones_the_code_used_before():
    assert config == {
        "llm": {"model": "gemini-3.8-flash", "temperature": 0},
        "predict": {"at_once": 4},
        "data": {"timeout_seconds": 20, "cache_seconds": 600},
    }


def test_the_code_uses_the_config():
    assert MODEL == config["llm"]["model"]
    for agent in AGENTS:
        assert agent.model == config["llm"]["model"]
        assert agent.generate_content_config.temperature == config["llm"]["temperature"]
    assert predict.AT_ONCE == config["predict"]["at_once"]
    assert games.load_games.cache.ttl == config["data"]["cache_seconds"]


def test_numbers_the_instructions_say_in_words_stay_in_the_code():
    # The model reads "last five games" and "about 42 percent ... home wins".
    assert games.RECENT == 5
    assert "last five games" in games.recent_games.__doc__
    assert score.GUESS == {"home_win": 42, "draw": 30, "away_win": 28}
    assert "42 percent of games were home wins, 30 percent draws" in predictor.instruction.replace("\n", " ")
