from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.features.manager_change_features import (
    calculate_manager_change_features,
    generate_manager_change_features,
)


def _manager_matches() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 3,
            "away_score": 0,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "home_manager": "Coach A",
            "away_manager": "Coach B",
            "created_at": "2024-01-01T00:00:00Z",
        },
        {
            "match_id": 2,
            "date": "2024-01-08",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 1,
            "away_score": 1,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "home_manager": "Coach A",
            "away_manager": "Coach B",
            "created_at": "2024-01-08T00:00:00Z",
        },
        {
            "match_id": 3,
            "date": "2024-01-15",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 0,
            "away_score": 5,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "home_manager": "Coach A",
            "away_manager": "Coach B",
            "created_at": "2024-01-15T00:00:00Z",
        },
        {
            "match_id": 4,
            "date": "2024-01-22",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 0,
            "away_score": 0,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "home_manager": "Coach C",
            "away_manager": "Coach B",
            "created_at": "2024-01-22T00:00:00Z",
        },
    ])


def test_manager_third_game_uses_only_first_two_games() -> None:
    features = calculate_manager_change_features(_manager_matches())
    third_game = features[(features["match_id"] == 3) & (features["team"] == "Team A")].iloc[0]

    assert third_game["matches_since_manager_change"] == 2
    assert third_game["days_since_manager_change"] == 14
    assert third_game["manager_first_3_games_record_before_match"] == 2.0
    assert third_game["team_form_since_manager_change_before_match"] == 2.0


def test_new_manager_uses_team_form_before_change_and_no_future_results() -> None:
    features = calculate_manager_change_features(_manager_matches())
    fourth_game = features[(features["match_id"] == 4) & (features["team"] == "Team A")].iloc[0]

    assert fourth_game["matches_since_manager_change"] == 0
    assert fourth_game["manager_first_3_games_record_before_match"] == 1.0
    assert fourth_game["team_form_before_manager_change"] == 4 / 3
    assert fourth_game["team_form_since_manager_change_before_match"] == 1.0
    assert fourth_game["manager_settling_period_signal"] == 1.0


def test_manager_change_features_are_written_to_database(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        _manager_matches().to_sql("matches", conn, if_exists="append", index=False)

    generated = generate_manager_change_features(db_path)
    stored = read_table(db_path, "manager_change_features")

    assert len(generated) == 8
    assert len(stored) == 8
    assert "manager_historical_points_per_game_before_match" in stored.columns

