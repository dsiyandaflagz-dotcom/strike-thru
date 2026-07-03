from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.features.build_feature_table import (
    MODEL_FEATURE_COLUMNS,
    generate_feature_table,
)


def _seed_matches(db_path: Path) -> None:
    create_schema(db_path)
    matches = pd.DataFrame([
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
            "neutral": 1,
            "created_at": "2024-01-08T00:00:00Z",
        },
    ])
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)


def test_feature_table_outputs_one_numeric_model_row_per_match(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    output_csv = tmp_path / "feature_rows.csv"
    _seed_matches(db_path)

    features = generate_feature_table(db_path, output_csv)
    stored = read_table(db_path, "feature_rows")

    assert len(features) == 2
    assert len(stored) == 2
    assert output_csv.exists()
    assert set(features["match_id"]) == {1, 2}
    assert {"result_label", "home_win", "draw", "away_win", "home_score", "away_score"}.issubset(features.columns)
    for column in MODEL_FEATURE_COLUMNS:
        assert pd.api.types.is_numeric_dtype(features[column]), column


def test_feature_table_uses_neutral_defaults_when_advanced_data_is_missing(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    output_csv = tmp_path / "feature_rows.csv"
    _seed_matches(db_path)

    features = generate_feature_table(db_path, output_csv)
    first = features[features["match_id"] == 1].iloc[0]

    assert first["home_pre_match_elo"] == 1500
    assert first["away_pre_match_elo"] == 1500
    assert first["home_last_5_points_per_game"] == 1.0
    assert first["away_last_5_points_per_game"] == 1.0
    assert first["missing_advanced_data_warning"] == 1
    assert "advanced_data_missing_neutral_defaults_used" in first["missing_data_warnings"]
    assert "home_manager_change_missing" in first["missing_data_warnings"]
    assert first["data_coverage_score"] == 1.0
    assert first["home_manager_change_days"] == 0.0
    assert first["away_manager_change_days"] == 0.0
    assert first["home_manager_change_known"] == 0.0
    assert first["away_manager_change_known"] == 0.0


def test_feature_table_uses_manager_change_features_when_available(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    output_csv = tmp_path / "feature_rows.csv"
    _seed_matches(db_path)
    manager_features = pd.DataFrame([
        {
            "match_id": 1,
            "team_id": 1,
            "days_since_change": 30,
            "matches_since_change": 4,
            "feature_value": 1.0,
            "created_at": "2024-01-01T00:00:00Z",
        }
    ])
    with sqlite3.connect(db_path) as conn:
        manager_features.to_sql("manager_change_features", conn, if_exists="append", index=False)

    features = generate_feature_table(db_path, output_csv)
    first = features[features["match_id"] == 1].iloc[0]

    assert first["home_manager_change_days"] == 30.0
    assert first["home_manager_change_matches"] == 4.0
    assert first["home_manager_change_known"] == 1.0
    assert first["away_manager_change_known"] == 0.0


def test_feature_table_ignores_future_manager_change_features(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    output_csv = tmp_path / "feature_rows.csv"
    _seed_matches(db_path)
    future_manager_features = pd.DataFrame([
        {
            "match_id": 1,
            "team_id": 1,
            "days_since_change": 999,
            "matches_since_change": 99,
            "feature_value": 1.0,
            "feature_available_date": "2024-02-01",
            "created_at": "2024-02-01T00:00:00Z",
        }
    ])
    with sqlite3.connect(db_path) as conn:
        future_manager_features.to_sql("manager_change_features", conn, if_exists="append", index=False)

    features = generate_feature_table(db_path, output_csv)
    first = features[features["match_id"] == 1].iloc[0]

    assert first["home_manager_change_days"] == 0.0
    assert first["home_manager_change_matches"] == 0.0
    assert first["home_manager_change_known"] == 0.0
