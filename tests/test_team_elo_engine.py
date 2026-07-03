from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.ratings.elo_config import EloConfig
from src.ratings.elo_engine import calculate_elo_history, expected_home_score
from src.ratings.team_elo_engine import generate_team_elo_history


def _insert_matches(db_path: Path, matches: pd.DataFrame) -> None:
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)


def test_team_elo_engine_writes_canonical_tables_chronologically(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)
    _insert_matches(db_path, pd.DataFrame([
        {
            "match_id": 2,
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
            "match_id": 1,
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 5,
            "away_score": 0,
            "competition": "final",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-01T00:00:00Z",
        },
    ]))

    history = generate_team_elo_history(db_path, EloConfig())
    canonical_history = read_table(db_path, "team_elo_history")
    current = read_table(db_path, "current_team_elo")

    assert len(history) == 4
    assert len(canonical_history) == 4
    assert len(current) == 2

    first_match = history[history["match_id"] == 1].sort_values("is_home", ascending=False)
    second_match = history[history["match_id"] == 2].sort_values("is_home", ascending=False)

    assert first_match["pre_match_elo"].tolist() == [1500.0, 1500.0]
    assert first_match.iloc[0]["goal_difference_multiplier"] == 1.75
    assert second_match.iloc[1]["pre_match_elo"] == first_match.iloc[0]["post_match_elo"]
    assert second_match.iloc[0]["pre_match_elo"] == first_match.iloc[1]["post_match_elo"]


def test_team_elo_draw_and_neutral_venue_are_handled() -> None:
    config = EloConfig(home_advantage=60, neutral_home_advantage=0)

    assert expected_home_score(1500, 1500, True, config) == 0.5
    assert expected_home_score(1500, 1500, False, config) > 0.5

    history = calculate_elo_history(pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 1,
            "away_score": 1,
            "competition": "league",
            "neutral": 1,
        }
    ]), EloConfig(home_advantage=60, neutral_home_advantage=0))

    assert history["result"].tolist() == [0.5, 0.5]
    assert history["elo_change"].round(8).tolist() == [0.0, 0.0]
