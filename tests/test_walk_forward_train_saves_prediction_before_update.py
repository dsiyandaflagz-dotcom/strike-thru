import json

import pandas as pd

from src.cli.load_matches import load_matches_from_path
from src.cli.walk_forward_train import walk_forward_train
from src.database.db import read_table


def test_walk_forward_train_saves_prediction_before_update(tmp_path) -> None:
    db_path = tmp_path / "football.sqlite3"
    csv_path = tmp_path / "matches.csv"
    config = tmp_path / "config.yaml"
    config.write_text(f"database_path: {db_path.as_posix()}\n", encoding="utf-8")
    pd.DataFrame([
        {"date": "2024-01-01", "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0, "competition": "L", "season": "2024", "country": "X", "neutral": 0},
        {"date": "2024-01-02", "home_team": "A", "away_team": "B", "home_goals": 0, "away_goals": 1, "competition": "L", "season": "2024", "country": "X", "neutral": 0},
    ]).to_csv(csv_path, index=False)
    load_matches_from_path(csv_path, db_path)

    result = walk_forward_train(str(config))
    predictions = read_table(db_path, "walk_forward_predictions")
    snapshots = read_table(db_path, "walk_forward_state_snapshots")
    first_state = json.loads(snapshots.iloc[0]["state_json"])

    assert result["walk_forward_predictions"] == 2
    assert predictions.iloc[0]["result_revealed"] == 0
    assert first_state["matches_revealed_before_prediction"] == 0

