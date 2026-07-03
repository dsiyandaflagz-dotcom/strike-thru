from pathlib import Path
import sqlite3

import pandas as pd

from src.database.schema import create_schema
from src.features.build_feature_table import FEATURE_ROW_COLUMNS, MODEL_FEATURE_COLUMNS
from src.learning.error_analysis import build_prediction_analysis_frame, generate_error_analysis


def _seed(db_path: Path) -> None:
    create_schema(db_path)
    matches = pd.DataFrame([
        {
            "match_id": 1,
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
    predictions = pd.DataFrame([
        {
            "run_id": "wf",
            "match_id": 1,
            "state_snapshot_id": 1,
            "prediction_order": 1,
            "predicted_at": "2024-01-01T00:00:00Z",
            "home_win_prob": 0.45,
            "draw_prob": 0.20,
            "away_win_prob": 0.35,
            "expected_home_goals": 1.4,
            "expected_away_goals": 1.1,
            "result_revealed": 0,
            "created_at": "2024-01-01T00:00:00Z",
        }
    ])
    feature_row = {column: 0 for column in FEATURE_ROW_COLUMNS}
    feature_row.update({
        "match_id": 1,
        "date": "2024-01-01",
        "home_team": "Team A",
        "away_team": "Team B",
        "competition": "league",
        "country": "Country Y",
        "neutral": 0,
        "result_label": 1,
        "draw": 1,
        "home_score": 1,
        "away_score": 1,
        "data_coverage_score": 0.8,
        "missing_advanced_data_warning": 1,
        "missing_data_warnings": "manager_change_features_missing",
        "created_at": "2024-01-01T00:00:00Z",
    })
    for column in MODEL_FEATURE_COLUMNS:
        feature_row.setdefault(column, 0.0)
    features = pd.DataFrame([feature_row], columns=FEATURE_ROW_COLUMNS)
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)
        predictions.to_sql("walk_forward_predictions", conn, if_exists="append", index=False)
        features.to_sql("feature_rows", conn, if_exists="append", index=False)


def test_error_analysis_imports_and_generates_reports(tmp_path: Path) -> None:
    db_path = tmp_path / "football.sqlite3"
    reports_dir = tmp_path / "reports"
    _seed(db_path)

    frame = build_prediction_analysis_frame(db_path)
    report = generate_error_analysis(db_path, reports_dir)

    assert len(frame) == 1
    assert report["rows"] == 1
    assert "draw_quality" in report
    assert (reports_dir / "error_analysis.md").exists()
    assert (reports_dir / "error_analysis.json").exists()
    assert report["model_registry_feed"]["recommended_fields"]
