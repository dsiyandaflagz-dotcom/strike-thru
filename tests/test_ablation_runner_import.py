from pathlib import Path
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.features.build_feature_table import FEATURE_ROW_COLUMNS, MODEL_FEATURE_COLUMNS
from src.learning.ablation_runner import ABLATION_GROUPS, run_ablation


def _feature_row(match_id: int, date: str, result_label: int) -> dict[str, object]:
    row = {column: 0 for column in FEATURE_ROW_COLUMNS}
    row.update({
        "match_id": match_id,
        "date": date,
        "home_team": f"Team {match_id}",
        "away_team": f"Team {match_id + 1}",
        "competition": "league",
        "country": "Country Y",
        "neutral": 0,
        "result_label": result_label,
        "home_win": 1 if result_label == 2 else 0,
        "draw": 1 if result_label == 1 else 0,
        "away_win": 1 if result_label == 0 else 0,
        "home_score": 2 if result_label == 2 else 1,
        "away_score": 1 if result_label != 0 else 2,
        "home_pre_match_elo": 1500 + match_id,
        "away_pre_match_elo": 1490,
        "elo_difference": 10 + match_id,
        "home_last_5_points_per_game": 1.0 + match_id / 10,
        "away_last_5_points_per_game": 1.0,
        "home_advantage_applies": 1,
        "data_coverage_score": 1.0,
        "missing_advanced_data_warning": 1,
        "missing_data_warnings": "advanced_modules_missing",
        "created_at": "2024-01-01T00:00:00Z",
    })
    for column in MODEL_FEATURE_COLUMNS:
        row.setdefault(column, 0.0)
    return row


def test_ablation_runner_imports_and_generates_csv(tmp_path: Path) -> None:
    db_path = tmp_path / "football.sqlite3"
    reports_dir = tmp_path / "reports"
    create_schema(db_path)
    rows = [_feature_row(index + 1, f"2024-01-{index + 1:02d}", index % 3) for index in range(6)]
    with sqlite3.connect(db_path) as conn:
        pd.DataFrame(rows, columns=FEATURE_ROW_COLUMNS).to_sql("feature_rows", conn, if_exists="append", index=False)

    results = run_ablation(db_path, reports_dir, run_id="test_ablation")
    stored = read_table(db_path, "ablation_results")

    assert set(ABLATION_GROUPS).issubset(set(results["feature_group"]))
    assert "advanced_modules_later" in set(results["feature_group"])
    assert (reports_dir / "ablation_results.csv").exists()
    assert not stored.empty

