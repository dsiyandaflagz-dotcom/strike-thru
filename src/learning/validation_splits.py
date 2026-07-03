from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema


SPLIT_NAMES = [
    "training_set",
    "evolution_validation_set",
    "promotion_holdout_set",
    "locked_final_test_set",
]

USAGE_POLICIES = {
    "training_set": "train_candidate_models",
    "evolution_validation_set": "rank_candidate_systems",
    "promotion_holdout_set": "check_best_candidate_per_generation",
    "locked_final_test_set": "final_audit_only_never_promotion_tuning_feature_selection_or_evo_dev_mutation",
}


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def _sort_rows(rows: pd.DataFrame) -> pd.DataFrame:
    df = rows.copy()
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    sort_columns = ["date"]
    if "kickoff_time" in df.columns:
        sort_columns.append("kickoff_time")
    if "match_id" in df.columns:
        sort_columns.append("match_id")
    return df.sort_values(sort_columns).reset_index(drop=True)


def _split_sizes(n_rows: int, fractions: tuple[float, float, float, float]) -> list[int]:
    if n_rows <= 0:
        return [0, 0, 0, 0]
    raw = [int(n_rows * fraction) for fraction in fractions]
    while sum(raw) < n_rows:
        remainders = [(n_rows * fractions[index]) - raw[index] for index in range(4)]
        raw[remainders.index(max(remainders))] += 1
    while sum(raw) > n_rows:
        largest = raw.index(max(raw))
        raw[largest] -= 1
    if n_rows >= 4:
        for index in range(4):
            if raw[index] == 0:
                donor = max(range(4), key=lambda item: raw[item])
                raw[donor] -= 1
                raw[index] += 1
    return raw


def create_chronological_splits(
    rows: pd.DataFrame,
    fractions: tuple[float, float, float, float] = (0.70, 0.15, 0.10, 0.05),
) -> pd.DataFrame:
    """Create four non-overlapping chronological split membership rows."""
    if rows.empty:
        return pd.DataFrame(columns=["split_name", "match_id", "date", "split_order", "usage_policy", "locked", "created_at"])
    if abs(sum(fractions) - 1.0) > 1e-8:
        raise ValueError("Split fractions must sum to 1.0")

    ordered = _sort_rows(rows)
    sizes = _split_sizes(len(ordered), fractions)
    output_rows: list[dict[str, Any]] = []
    start = 0
    created_at = pd.Timestamp.utcnow().isoformat()
    for split_order, (split_name, size) in enumerate(zip(SPLIT_NAMES, sizes), start=1):
        chunk = ordered.iloc[start:start + size]
        start += size
        for _, row in chunk.iterrows():
            output_rows.append({
                "split_name": split_name,
                "match_id": int(row["match_id"]),
                "date": row["date"].date().isoformat(),
                "split_order": split_order,
                "usage_policy": USAGE_POLICIES[split_name],
                "locked": 1 if split_name == "locked_final_test_set" else 0,
                "created_at": created_at,
            })
    return pd.DataFrame(output_rows)


def validate_split_integrity(splits: pd.DataFrame) -> None:
    if splits.empty:
        return
    required = set(SPLIT_NAMES)
    present = set(splits["split_name"])
    enough_matches_for_all_splits = splits["match_id"].dropna().nunique() >= len(SPLIT_NAMES)
    if enough_matches_for_all_splits and not required.issubset(present):
        raise ValueError(f"Missing validation splits: {sorted(required - present)}")
    duplicates = splits["match_id"][splits["match_id"].duplicated()].tolist()
    if duplicates:
        raise ValueError(f"Matches may not appear in more than one split: {duplicates}")
    ordered = splits.sort_values(["date", "match_id"])
    split_orders = ordered["split_order"].tolist()
    if split_orders != sorted(split_orders):
        raise ValueError("Validation splits must be chronological and non-overlapping.")
    locked = splits[splits["split_name"] == "locked_final_test_set"]
    if not locked.empty and not locked["locked"].eq(1).all():
        raise ValueError("locked_final_test_set must be marked locked.")


def write_validation_splits(db_path: str | Path, splits: pd.DataFrame) -> int:
    if splits.empty:
        return 0
    validate_split_integrity(splits)
    columns = ["split_name", "match_id", "date", "split_order", "usage_policy", "locked", "created_at"]
    rows = [tuple(row[column] for column in columns) for _, row in splits.iterrows()]
    placeholders = ", ".join(["?"] * len(columns))
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.execute("DELETE FROM validation_splits WHERE match_id IS NOT NULL")
        conn.executemany(
            f"INSERT INTO validation_splits ({', '.join(columns)}) VALUES ({placeholders})",
            rows,
        )
        conn.commit()
        return conn.total_changes - before


def generate_validation_splits(db_path: str | Path, config: dict[str, Any] | None = None) -> pd.DataFrame:
    create_schema(db_path)
    feature_rows = safe_read_table(db_path, "feature_rows")
    source = feature_rows if not feature_rows.empty else safe_read_table(db_path, "matches")
    splits = create_chronological_splits(source)
    write_validation_splits(db_path, splits)
    return splits


def main() -> None:
    parser = argparse.ArgumentParser(description="Create chronological validation split membership")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    splits = generate_validation_splits(get_database_path(config), config)
    print(f"Generated {len(splits)} validation split rows.")


if __name__ == "__main__":
    main()
