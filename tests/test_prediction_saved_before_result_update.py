from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.learning.walk_forward_backtest import run_walk_forward_backtest


def test_prediction_is_saved_before_error_update(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)
    matches = pd.DataFrame([
        {
            "match_id": 1,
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
        }
    ])
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)

    run_walk_forward_backtest(db_path, run_id="wf_order")
    predictions = read_table(db_path, "walk_forward_predictions")
    errors = read_table(db_path, "walk_forward_error_history")

    assert len(predictions) == 1
    assert len(errors) == 1
    assert predictions.iloc[0]["prediction_order"] == 1
    assert predictions.iloc[0]["result_revealed"] == 0
    assert predictions.iloc[0]["created_at"] <= errors.iloc[0]["created_at"]
    assert errors.iloc[0]["metric_name"] == "brier_score"

