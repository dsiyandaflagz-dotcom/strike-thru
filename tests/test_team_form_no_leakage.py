from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.features.team_form import calculate_team_form_features, generate_team_form_features


def test_rolling_form_excludes_current_match_and_uses_neutral_defaults() -> None:
    matches = pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 5,
            "away_score": 0,
            "neutral": 0,
        },
        {
            "match_id": 2,
            "date": "2024-01-08",
            "home_team_id": 2,
            "away_team_id": 1,
            "home_team": "Team B",
            "away_team": "Team A",
            "home_score": 0,
            "away_score": 0,
            "neutral": 1,
        },
    ])

    features = calculate_team_form_features(matches)
    first_team_a = features[(features["match_id"] == 1) & (features["team"] == "Team A")].iloc[0]
    second_team_a = features[(features["match_id"] == 2) & (features["team"] == "Team A")].iloc[0]
    second_team_b = features[(features["match_id"] == 2) & (features["team"] == "Team B")].iloc[0]

    assert first_team_a["last_5_points_per_game"] == 1.0
    assert first_team_a["last_5_goals_for"] == 0.0
    assert second_team_a["last_5_points_per_game"] == 3.0
    assert second_team_a["last_5_goals_for"] == 5.0
    assert second_team_a["last_5_goals_against"] == 0.0
    assert second_team_b["last_5_points_per_game"] == 0.0
    assert second_team_b["failed_to_score_rate_last_5"] == 1.0
    assert second_team_b["last_5_goals_for"] == 0.0
    assert second_team_b["last_5_points_per_game"] == 0.0


def test_team_form_values_are_numeric_and_written_to_database(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)
    matches = pd.DataFrame([
        {
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 1,
            "away_score": 1,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-01T00:00:00Z",
        }
    ])
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)

    generated = generate_team_form_features(db_path)
    stored = read_table(db_path, "team_form_features")
    canonical = read_table(db_path, "rolling_form_features")
    numeric_columns = [
        "last_5_points_per_game",
        "last_10_points_per_game",
        "last_5_goals_for",
        "last_5_goals_against",
        "clean_sheet_rate_last_5",
        "failed_to_score_rate_last_5",
        "recent_form_score",
    ]

    assert len(generated) == 2
    assert len(stored) == 2
    assert len(canonical) == 2
    for column in numeric_columns:
        assert pd.api.types.is_numeric_dtype(stored[column])
        assert pd.api.types.is_numeric_dtype(canonical[column])
