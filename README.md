# Premier League Debate Agents: Two Agents Argue, a Judge Predicts

A multi-agent system that predicts Premier League games by **debate**. One agent argues for the home team, another argues for the away team, and a judge who sees only their cases gives the chance of a home win, a draw and an away win. A **single agent with the same tools** predicts the same games, and both are scored against the real results. Every prediction is saved **before kickoff**. Built with Google ADK, Gemini and Pydantic.

*This is an independent learning project. It is not betting advice, and it is not affiliated with the Premier League or any club.*

---

## At a Glance

| | Single agent | Debate team |
|---|---|---|
| Model calls per game | 1 agent | 3 agents: home, away and judge |
| Predictions saved before kickoff | 20 | 20 |
| Tokens for 10 games (latest round) | **40,768** | **93,452** (2.3 times as many) |
| Average time per game (latest round) | **11.6 s** | **20.4 s** |
| Same favorite as the other version | 10 of 10 games | 10 of 10 games |
| Score against real results | *waiting for the January 1–3, 2027 games* | *waiting for the January 1–3, 2027 games* |

There are **no accuracy results yet**. The table shows what the debate costs. Whether it predicts any better is the question the scores will answer. See [What This Evaluation Does Not Show](#what-this-evaluation-does-not-show).

---

## Table of Contents

- [At a Glance](#at-a-glance)
- [Overview](#overview)
- [Design Questions](#design-questions)
- [Data](#data)
- [How It Works](#how-it-works)
- [Key Design Decisions and Findings](#key-design-decisions-and-findings)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [How to Run](#how-to-run)
- [Evaluation](#evaluation)
- [Testing](#testing)
- [Known Limitations](#known-limitations)
- [Ideas for Extension](#ideas-for-extension)
- [Related Projects](#related-projects)
- [Data Source](#data-source)

---

## Overview

Multi-agent systems are often assumed to be better than one agent. They always cost more, so it is worth checking. This project gives one agent and a team of three the same tools, the same model and the same games, and then measures both.

For each game, the system:

1. **Looks up both teams** in this season's real results. The agents are told never to use results they remember.
2. **Predicts twice**: once with the single agent, and once with the debate team.
3. **Saves both predictions** with the time, the token count and how long they took.
4. **Scores them** once the game is over, and compares them with a simple guess.

---

## Design Questions

- Does a debate between two agents predict better than one agent with the same facts?
- If it does, is the difference worth more than twice the tokens?
- Do agents that argue for a side stay honest about its weaknesses?
- How much does a prediction change when the agents see a whole season instead of five games?
- How do you prove that a prediction was made before the game?

---

## Data

All data comes from [football-data.co.uk](https://www.football-data.co.uk) and is downloaded when it is needed. Nothing is stored in this repository except the predictions.

| File | Used for |
|---|---|
| `mmz4281/2627/E0.csv` | Every result of the 2026–27 season, with goals and expected goals (xG) |
| `fixtures.csv` | The next round of games |

The first round was predicted with **180 games** played, from August 21 to December 30, 2026:

| Result | Share of games | Simple guess used for scoring |
|---|---|---|
| Home win | 40.6% | 42% |
| Draw | 29.4% | 30% |
| Away win | 30.0% | 28% |

**Expected goals** measure how good a team's chances were. A team that wins while creating less than its opponent may have been lucky, so the agents are told that xG says more than the score.

---

## How It Works

### The debate team

```
                 ┌── home_agent ──┐
                 │  argues for    │
 "Leeds vs  ─────┤  the home team ├──► join_cases ──► judge ──► home / draw / away %
  Everton"       │                │                  (no tools)
                 └── away_agent ──┘
                    argues for
                    the away team
```

The home and away agents run **at the same time** in an ADK `Workflow`. Each returns a `Case`, and a `JoinNode` waits for both before the judge starts.

| Agent | Tools | Returns |
|---|---|---|
| `home_agent`, `away_agent` | `recent_games`, `season_record` | `Case`: two to four points with numbers, and the team's **biggest weakness** |
| `judge` | none | `Prediction`: a reason and three chances |
| `predictor` (the single agent) | `recent_games`, `season_record` | `Prediction` |
| `form_agent` (the first step) | `recent_games` | A short description of one team's form |

All of them use `gemini-3.8-flash` at temperature 0.

### The tools

| Tool | What it returns |
|---|---|
| `recent_games(team)` | The last five games from the team's side: score, xG, venue and result |
| `season_record(team)` | Wins, draws, losses and average xG, for home and away games separately |

An unknown name such as "Spurs" returns an error with every name that works, so the agent can correct itself.

### Predicting and scoring

- `predict.py` asks both versions about every game that hasn't started, four at a time. A saved prediction is never made again, and a failed one is not saved, so running it twice fills in only what is missing.
- `score.py` leaves out any prediction that was saved after kickoff.

---

## Key Design Decisions and Findings

**The judge never sees the data.** It gets only the two cases. This keeps the comparison clean: if the team does better, the debate did it, and not a third look at the same numbers.

**Each side has to name its weakness.** Two agents that only praise their own team would give the judge nothing to weigh. The weakness comes from the agent with the most reason to hide it, so the judge is told to take it seriously.

**The reason comes before the chances.** In the output schema, `reason` is the field before the percentages, so the model has to explain the evidence before it picks the numbers.

**Five games were not enough.** The first round used only each team's last five games. The same ten games were then predicted again with the full season record:

| | Single agent | Debate team |
|---|---|---|
| Average change in each chance | 2.7 points | 2.1 points |
| Favorite changed | Bournemouth vs Aston Villa | Bournemouth vs Aston Villa |

In that game, both versions moved from Aston Villa to Bournemouth. Both rounds are kept and scored separately, which will show whether the extra data helped.

**The two versions rarely disagree.** They picked the same favorite in all 10 games in both rounds. Their chances differed by 1.9 points on average with five games, and by 2.9 points with the full season.

---

## Project Structure

```
premier-league-debate-agents/
│
├── README.md
├── .github/workflows/ci.yml     # GitHub runs ruff and the offline tests on every push
├── pyproject.toml               # Package settings: name, dependencies, pytest and ruff config
├── config.yaml                  # Model, temperature, predictions at once, download timeout and cache time
├── .env                         # Not committed: the Gemini API key
│
├── src/match_predictor/         # The installable package: import match_predictor
│   ├── games.py                 # Downloads the season; the two tools; the next round
│   ├── predict.py               # Asks both versions, saves their predictions
│   ├── score.py                 # Brier scores against the real results
│   ├── utils/config.py          # Reads config.yaml
│   └── agents/
│       ├── form_agent/          # Describes one team's form
│       ├── predictor/           # The single agent
│       └── team/                # Home agent, away agent and judge
│
├── data/
│   ├── predictions.jsonl        # Round 1: last five games only
│   └── predictions_season.jsonl # Round 2: with the full season record
│
└── tests/                       # 28 offline tests in 6 files
```

| Part | Lines (rounded) |
|---|---|
| Application | 590 |
| Tests | 410 |

---

## Requirements

Python 3.11 or newer (developed on 3.13) and a Gemini API key. The packages are listed in `pyproject.toml`:

```
google-adk
httpx
cachetools
python-dotenv
tzdata          (Windows only)
```

The tests also need `pytest`.

---

## How to Run

1. Clone the repository and create a virtual environment:
   ```powershell
   git clone https://github.com/aarshdesai-ds/premier-league-debate-agents.git
   cd premier-league-debate-agents
   python -m venv venv
   venv\Scripts\activate
   ```

2. Install the project, plus `pytest` and `ruff`:
   ```powershell
   python -m pip install -e ".[dev]"
   ```

3. Create a `.env` file in the project folder:
   ```
   GOOGLE_API_KEY=your-key-here
   ```

4. Ask about one game. The home team comes first:
   ```powershell
   adk run src/match_predictor/agents/predictor
   adk run src/match_predictor/agents/team
   ```

5. Predict the next round, before it starts:
   ```powershell
   python -m match_predictor.predict
   ```

6. Score it after the games:
   ```powershell
   python -m match_predictor.score
   ```

Steps 4 and 5 call the real model.

---

## Evaluation

Each prediction gets a **Brier score**: the squared distance between the three chances and what happened, added up. **0 is perfect and 2 is the worst.** Each one is compared with a simple guess that gives every game 42% home win, 30% draw and 28% away win. On this season's 180 games, that guess scores about **0.66**, so a version has to stay below that to be worth anything.

### Predictions for January 1–3, 2027

Home win / draw / away win, in percent, with the full season record:

| Home | Away | Single agent | Debate team |
|---|---|---|---|
| Leeds | Everton | 58 / 25 / 17 | 54 / 27 / 19 |
| Brighton | Man United | 57 / 24 / 19 | 53 / 26 / 21 |
| Arsenal | Ipswich | 72 / 18 / 10 | 69 / 20 / 11 |
| Brentford | Crystal Palace | 55 / 26 / 19 | 48 / 30 / 22 |
| Liverpool | Coventry | 69 / 20 / 11 | 65 / 22 / 13 |
| Nott'm Forest | Fulham | 54 / 27 / 19 | 47 / 31 / 22 |
| Sunderland | Hull | 44 / 29 / 27 | 45 / 32 / 23 |
| Bournemouth | Aston Villa | 40 / 28 / 32 | 36 / 31 / 33 |
| Chelsea | Newcastle | 48 / 27 / 25 | 48 / 27 / 25 |
| Man City | Tottenham | 62 / 23 / 15 | 56 / 24 / 20 |

### What it costs

| Round | Version | Tokens | Average time per game |
|---|---|---|---|
| Last five games | Single agent | 33,926 | 20.2 s |
| Last five games | Debate team | 85,660 | 32.9 s |
| Full season | Single agent | 40,768 | 11.6 s |
| Full season | Debate team | 93,452 | 20.4 s |

### What This Evaluation Does Not Show

- **There are no results yet.** Nothing here says that either version predicts well.
- **Ten games are far too few.** One surprise result can decide which version looks better. It will take many rounds to tell them apart.
- **The two rounds cover the same games**, so they are not independent evidence.
- **The simple guess is a low bar.** Betting odds are a much harder one, and they are not compared here.
- **Each game was predicted once.** Answers can change a little between runs, even at temperature 0.

---

## Testing

**28 tests pass in about two seconds**, with no downloads, no real model calls and no API key.

| Area | Tests |
|---|---|
| Scoring | 9 |
| Games and tools | 8 |
| Predicting a round | 3 |
| Agents | 2 |
| Debate team, with a fake model | 2 |
| Settings read from `config.yaml` | 4 |

```powershell
python -m pytest -m "not llm"
```

`-m "not llm"` skips any test marked `llm`, which would call Gemini. None are marked yet, so today it runs all 28.

Before pushing, the same checks GitHub runs:

```powershell
ruff check .
ruff format --check .
```

**CI:** every push to `main` and every pull request runs these checks on GitHub (`.github/workflows/ci.yml`). `GOOGLE_API_KEY` comes from the repository secret, never from a file.

**The tests were tested too.** Bugs were planted one at a time in copies of the code, and the tests caught all of them. These rounds were run by hand and are not part of the repository.

---

## Known Limitations

- **The agents see only results and xG.** They know nothing about injuries, suspensions, transfers or rest.
- **Premier League only**, and only the 2026–27 season. The season is set in `RESULTS_URL`.
- **Promoted teams and new managers get no special treatment.**
- **Results appear when the website adds them**, which can take a day or so.
- **The simple guess is fixed.** It was set during the season and is not updated.
- **One model provider.**

---

## Ideas for Extension

### 1. Score many more games
Keep predicting every round, or test on games already played, with the data cut off at the day before each one.

### 2. Compare with betting odds
Turn the odds into chances and score them the same way.

### 3. Add injuries and rest
The [NBA version](#related-projects) shows how much these can matter.

### 4. Repeat each prediction
Ask three times and report the range, to see how steady the answers are.

---

## Related Projects

- [NBA Specialist Agents](https://github.com/aarshdesai-ds/nba-specialist-agents): the same test with a different kind of team. There, agents **specialize** in form, injuries or rest instead of arguing for a side.
- [Live Sports MCP Server](https://github.com/aarshdesai-ds/live-sports-mcp-server): makes the tools from both projects available to any AI app.

---

## Data Source

Results, expected goals and fixtures: [football-data.co.uk](https://www.football-data.co.uk). See the website for its terms of use.
