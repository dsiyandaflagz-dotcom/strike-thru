from pathlib import Path
from datetime import date, timedelta
import sqlite3

import pandas as pd

from src.database.db import read_table
from src.database.schema import create_schema
from src.learning.validation_splits import (
    SPLIT_NAMES,
    create_chronological_splits,
    generate_validation_splits,
    validate_split_integrity,
)


def _rows(n: int = 40) -> pd.DataFrame:
    start = date(2024, 1, 1)
    return pd.DataFrame([
        {
            "match_id": index + 1,
            "date": (start + timedelta(days=index)).isoformat(),
            "home_team_id": index + 1,
            "away_team_id": index + 101,
            "home_team": f"Team {index}",
            "away_team": f"Team {index + 1}",
        }
        for index in range(n)
    ])


def test_validation_splits_are_chronological_and_non_overlapping() -> None:
    splits = create_chronological_splits(_rows())
    validate_split_integrity(splits)

    assert set(splits["split_name"]) == set(SPLIT_NAMES)
    assert splits["match_id"].is_unique
    ordered = splits.sort_values(["date", "match_id"])
    assert ordered["split_order"].tolist() == sorted(ordered["split_order"].tolist())
    locked = splits[splits["split_name"] == "locked_final_test_set"]
    assert not locked.empty
    assert locked["locked"].eq(1).all()
    assert locked["usage_policy"].str.contains("final_audit_only").all()


def test_validation_splits_written_to_database(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)
    matches = _rows(20)
    matches["home_score"] = 1
    matches["away_score"] = 0
    matches["competition"] = "league"
    matches["country"] = "Country Y"
    matches["neutral"] = 0
    matches["created_at"] = "2024-01-01T00:00:00Z"
    with sqlite3.connect(db_path) as conn:
        matches.to_sql("matches", conn, if_exists="append", index=False)

    generated = generate_validation_splits(db_path)
    stored = read_table(db_path, "validation_splits")

    assert len(generated) == 20
    assert len(stored[stored["match_id"].notna()]) == 20
    assert stored["match_id"].dropna().is_unique
