from pathlib import Path

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.ratings.elo_config import EloConfig
from src.ratings.elo_engine import (
    build_current_ratings,
    calculate_elo_history,
    expected_home_score,
    generate_ratings_history,
)


def test_elo_generated_chronologically_and_written_to_history(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)

    matches = pd.DataFrame([
        {
            "date": "2024-01-08",
            "home_team_id": 2,
            "away_team_id": 1,
            "home_team": "Team B",
            "away_team": "Team A",
            "home_score": 0,
            "away_score": 0,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-08T00:00:00Z",
        },
        {
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 2,
            "away_score": 1,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-01T00:00:00Z",
        },
    ])
    matches.to_sql("matches", __import__("sqlite3").connect(db_path), if_exists="append", index=False)

    history = generate_ratings_history(db_path, EloConfig())
    stored = read_table(db_path, "ratings_history")
    current = read_table(db_path, "current_ratings")

    assert len(history) == 4
    assert len(stored) == 4
    assert len(current) == 2
    first_home = history[(history["date"] == "2024-01-01") & (history["team"] == "Team A")].iloc[0]
    assert first_home["pre_match_elo"] == 1500
    assert first_home["post_match_elo"] > first_home["pre_match_elo"]
    team_a_latest = history[history["team"] == "Team A"].sort_values(["date", "match_id"]).iloc[-1]
    team_a_current = current[current["team"] == "Team A"].iloc[0]
    assert team_a_current["rating"] == team_a_latest["post_match_elo"]


def test_draw_is_handled_as_half_point() -> None:
    history = calculate_elo_history(pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 1,
            "away_score": 1,
            "competition": "league",
            "neutral": 0,
        }
    ]), EloConfig(home_advantage=0))

    assert history["result"].tolist() == [0.5, 0.5]
    assert history["elo_change"].round(8).tolist() == [0.0, 0.0]


def test_neutral_venue_removes_home_advantage() -> None:
    config = EloConfig(home_advantage=60, neutral_home_advantage=0)

    neutral_expected = expected_home_score(1500, 1500, True, config)
    home_expected = expected_home_score(1500, 1500, False, config)

    assert neutral_expected == 0.5
    assert home_expected > neutral_expected


def test_elo_config_defaults_and_competition_weights() -> None:
    config = EloConfig()

    assert config.starting_rating == 1500
    assert config.k_factor == 30
    assert config.home_advantage == 60
    assert config.neutral_home_advantage == 0
    assert config.max_goal_difference_multiplier == 1.75
    assert config.competition_weights["friendly"] == 0.75
    assert config.competition_weights["final"] == 1.75
    assert config.competition_weights["unknown"] == 1.00


def test_build_current_ratings_from_latest_history() -> None:
    history = calculate_elo_history(pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 2,
            "away_score": 0,
            "competition": "league",
            "neutral": 0,
        }
    ]), EloConfig())

    current = build_current_ratings(history)

    assert set(current["team"]) == {"Team A", "Team B"}
    assert current.loc[current["team"] == "Team A", "rating"].iloc[0] > 1500
    assert current.loc[current["team"] == "Team B", "rating"].iloc[0] < 1500
