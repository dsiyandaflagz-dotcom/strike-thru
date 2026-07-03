from pathlib import Path
import json
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.learning.walk_forward_backtest import run_walk_forward_backtest


def _seed_matches(db_path: Path) -> None:
    create_schema(db_path)
    matches = pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 8,
            "away_score": 0,
            "competition": "final",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-01T00:00:00Z",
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
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "created_at": "2024-01-08T00:00:00Z",
        },
    ])
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)


def test_walk_forward_state_uses_only_past_matches(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    _seed_matches(db_path)

    predictions = run_walk_forward_backtest(db_path, run_id="wf_no_future")
    snapshots = read_table(db_path, "walk_forward_state_snapshots").sort_values("walk_forward_state_snapshot_id")
    first_state = json.loads(snapshots.iloc[0]["state_json"])
    second_state = json.loads(snapshots.iloc[1]["state_json"])

    assert len(predictions) == 2
    assert first_state["matches_revealed_before_prediction"] == 0
    assert first_state["ratings_before"] == {"Team A": 1500.0, "Team B": 1500.0}
    assert second_state["matches_revealed_before_prediction"] == 1
    assert second_state["ratings_before"]["Team A"] > 1500.0
    assert second_state["ratings_before"]["Team B"] < 1500.0

