from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.features.build_feature_table import FEATURE_ROW_COLUMNS, MODEL_FEATURE_COLUMNS
from src.learning.drift_monitor import generate_drift_report


def _feature_row(match_id: int, date: str) -> dict[str, object]:
    row = {column: 0 for column in FEATURE_ROW_COLUMNS}
    row.update({
        "match_id": match_id,
        "date": date,
        "home_team": f"Team {match_id}",
        "away_team": f"Team {match_id + 1}",
        "competition": "league",
        "country": "Country Y",
        "neutral": 0,
        "result_label": 2,
        "home_win": 1,
        "home_score": 2,
        "away_score": 1,
        "elo_difference": float(match_id),
        "home_last_5_points_per_game": 1.0 + match_id / 20,
        "away_last_5_points_per_game": 1.0,
        "data_coverage_score": 0.8 + match_id / 100,
        "missing_advanced_data_warning": 1,
        "missing_data_warnings": "advanced_modules_missing",
        "created_at": "2024-01-01T00:00:00Z",
    })
    for column in MODEL_FEATURE_COLUMNS:
        row.setdefault(column, 0.0)
    return row


def test_drift_monitor_imports_and_generates_reports(tmp_path: Path) -> None:
    db_path = tmp_path / "football.sqlite3"
    reports_dir = tmp_path / "reports"
    create_schema(db_path)
    matches = pd.DataFrame([
        {
            "match_id": index + 1,
            "date": f"2024-01-{index + 1:02d}",
            "home_team_id": index + 1,
            "away_team_id": index + 10,
            "home_team": f"Team {index}",
            "away_team": f"Team {index + 1}",
            "home_score": 1 + (index % 3),
            "away_score": index % 2,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-01T00:00:00Z",
        }
        for index in range(6)
    ])
    predictions = pd.DataFrame([
        {
            "run_id": "wf",
            "match_id": index + 1,
            "state_snapshot_id": index + 1,
            "prediction_order": index + 1,
            "predicted_at": f"2024-01-{index + 1:02d}T00:00:00Z",
            "home_win_prob": 0.45 + index / 100,
            "draw_prob": 0.25,
            "away_win_prob": 0.30 - index / 100,
            "expected_home_goals": 1.5,
            "expected_away_goals": 1.1,
            "result_revealed": 0,
            "created_at": f"2024-01-{index + 1:02d}T00:00:00Z",
        }
        for index in range(6)
    ])
    features = pd.DataFrame([
        _feature_row(index + 1, f"2024-01-{index + 1:02d}")
        for index in range(6)
    ], columns=FEATURE_ROW_COLUMNS)
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)
        predictions.to_sql("walk_forward_predictions", conn, if_exists="append", index=False)
        features.to_sql("feature_rows", conn, if_exists="append", index=False)

    report = generate_drift_report(db_path, reports_dir)
    stored = read_table(db_path, "drift_reports")

    assert "goals_drift" in report
    assert "feature_drift" in report
    assert "confidence_drift" in report
    assert (reports_dir / "drift_report.md").exists()
    assert (reports_dir / "drift_report.json").exists()
    assert not stored.empty

