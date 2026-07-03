from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, read_table
from ..database.schema import create_schema
from .elo_config import EloConfig, load_elo_config
from .elo_engine import (
    RATINGS_HISTORY_COLUMNS,
    build_current_ratings,
    calculate_elo_history,
    get_database_path,
)


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def write_team_elo_history(db_path: str | Path, elo_history: pd.DataFrame) -> int:
    """Write chronological team Elo rows to the canonical team_elo_history table."""
    if elo_history.empty:
        return 0
    rows = [
        tuple(row[column] for column in RATINGS_HISTORY_COLUMNS)
        for _, row in elo_history.iterrows()
    ]
    placeholders = ", ".join(["?"] * len(RATINGS_HISTORY_COLUMNS))
    columns = ", ".join(RATINGS_HISTORY_COLUMNS)
    sql = f"INSERT OR REPLACE INTO team_elo_history ({columns}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def write_current_team_elo(db_path: str | Path, current_ratings: pd.DataFrame) -> int:
    """Write latest team Elo values to the canonical current_team_elo table."""
    if current_ratings.empty:
        return 0
    rows = [
        (row["team"], float(row["rating"]), row["updated_at"])
        for _, row in current_ratings.iterrows()
    ]
    sql = """
        INSERT INTO current_team_elo (team, rating, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(team) DO UPDATE SET
            rating = excluded.rating,
            updated_at = excluded.updated_at
    """
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def generate_team_elo_history(db_path: str | Path, config: EloConfig | None = None) -> pd.DataFrame:
    """Calculate and persist team Elo without using a match's own result as pre-match input."""
    create_schema(db_path)
    matches = read_table(db_path, "matches")
    history = calculate_elo_history(matches, config)
    current = build_current_ratings(history)
    write_team_elo_history(db_path, history)
    write_current_team_elo(db_path, current)
    return history


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate chronological team Elo history")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    db_path = get_database_path(config)
    history = generate_team_elo_history(db_path, load_elo_config(config.get("elo", {})))
    print(f"Generated {len(history)} team Elo history rows.")


if __name__ == "__main__":
    main()

