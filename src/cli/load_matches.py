from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.database.schema import create_schema
from src.data_ingestion.load_matches_csv import (
    build_match_rows,
    get_competition_map,
    get_team_map,
    insert_competitions,
    insert_matches,
    insert_teams,
    parse_matches,
)
from src.data_ingestion.validate_source_files import raise_if_forbidden_columns

from .common import database_path, load_config


REQUIRED_PROMPT_COLUMNS = {"date", "home_team", "away_team", "home_goals", "away_goals", "competition", "season"}


def _csv_files(path: str | Path) -> list[Path]:
    source = Path(path)
    if source.is_dir():
        return sorted(source.glob("*.csv"))
    return [source]


def _canonicalize_csv(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    raise_if_forbidden_columns(df, "local_csv")
    missing = REQUIRED_PROMPT_COLUMNS.difference(df.columns)
    if missing and not {"home_score", "away_score"}.issubset(df.columns):
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    df = df.copy()
    if "home_goals" in df.columns:
        df["home_score"] = df["home_goals"]
    if "away_goals" in df.columns:
        df["away_score"] = df["away_goals"]
    df["country"] = df.get("country", "")
    df["neutral"] = df.get("neutral", df.get("neutral_venue", 0))
    df["round"] = df.get("stage", "")
    df["stadium"] = df.get("venue", "")
    df = df.dropna(subset=["home_team", "away_team"])
    if (pd.to_numeric(df["home_score"], errors="coerce") < 0).any() or (pd.to_numeric(df["away_score"], errors="coerce") < 0).any():
        raise ValueError("Invalid negative score in match file.")
    return df


def load_matches_from_path(path: str | Path, db_path: str | Path) -> int:
    create_schema(db_path)
    total = 0
    for csv_path in _csv_files(path):
        canonical = _canonicalize_csv(csv_path)
        temp_path = Path(db_path).parent / f"_canonical_{csv_path.name}"
        canonical.to_csv(temp_path, index=False)
        try:
            parsed = parse_matches(temp_path)
        finally:
            temp_path.unlink(missing_ok=True)
        insert_teams(Path(db_path), parsed)
        insert_competitions(Path(db_path), parsed)
        rows = build_match_rows(parsed, get_team_map(Path(db_path)), get_competition_map(Path(db_path)))
        total += insert_matches(Path(db_path), rows)
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Load match CSV file or folder.")
    parser.add_argument("--data", required=True)
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    inserted = load_matches_from_path(args.data, database_path(config))
    print(f"Loaded {inserted} new matches.")


if __name__ == "__main__":
    main()

