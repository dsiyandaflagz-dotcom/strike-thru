from __future__ import annotations

import argparse
from pathlib import Path
import sqlite3
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, read_table
from ..database.schema import create_schema
from ..entity_resolution.team_mapper import TeamMapper, make_team_key, normalize_team_name
from .validate_source_files import raise_if_forbidden_columns


REQUIRED_COLUMNS = {
    "date",
    "home_team",
    "away_team",
    "home_score",
    "away_score",
    "competition",
    "country",
    "neutral",
}

OPTIONAL_COLUMNS = {
    "season",
    "round",
    "city",
    "stadium",
    "home_coach",
    "away_coach",
    "home_manager",
    "away_manager",
    "kickoff_time",
}


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_config_path(config: dict[str, Any], flat_key: str, nested_key: str, default: str) -> Path:
    value = config.get(flat_key)
    if value is None:
        value = config.get(nested_key, {}).get("path")
    return Path(value or default)


def resolve_raw_matches_path(config: dict[str, Any]) -> Path:
    raw_path = get_config_path(config, "raw_matches_path", "raw_matches", "data/raw/matches.csv")
    if raw_path.exists():
        return raw_path

    sample_path = Path(config.get("sample_matches_path", "data/raw/sample_matches.csv"))
    if sample_path.exists():
        return sample_path

    return raw_path


def validate_columns(df: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def parse_matches(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    raise_if_forbidden_columns(df, "local_csv")
    validate_columns(df)
    df = df.copy()

    for column in OPTIONAL_COLUMNS:
        if column not in df.columns:
            df[column] = ""
    if "home_manager" in df.columns:
        df["home_manager"] = df["home_manager"].fillna("").astype(str).map(normalize_team_name)
    if "away_manager" in df.columns:
        df["away_manager"] = df["away_manager"].fillna("").astype(str).map(normalize_team_name)
    if "home_coach" in df.columns:
        df["home_coach"] = df["home_coach"].fillna("").astype(str).map(normalize_team_name)
    if "away_coach" in df.columns:
        df["away_coach"] = df["away_coach"].fillna("").astype(str).map(normalize_team_name)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if df["date"].isna().any():
        raise ValueError("Some dates could not be parsed")

    df["home_team"] = df["home_team"].map(normalize_team_name)
    df["away_team"] = df["away_team"].map(normalize_team_name)
    df["competition"] = df["competition"].astype(str).map(normalize_team_name)
    df["country"] = df["country"].astype(str).map(normalize_team_name)
    df["home_score"] = pd.to_numeric(df["home_score"], errors="raise").astype(int)
    df["away_score"] = pd.to_numeric(df["away_score"], errors="raise").astype(int)
    df["neutral"] = pd.to_numeric(df["neutral"], errors="coerce").fillna(0).astype(int)
    return df


def _now() -> str:
    return pd.Timestamp.utcnow().isoformat()


def insert_teams(db_path: Path, df: pd.DataFrame) -> None:
    known_teams = read_table(db_path, "teams")["display_name"].tolist()
    mapper = TeamMapper()
    teams = []
    for raw in pd.concat([df["home_team"], df["away_team"]]).dropna().unique():
        display_name = mapper.map(raw, known_teams)
        team_key = make_team_key(display_name)
        if not team_key:
            continue
        teams.append((team_key, display_name, _now()))
        if display_name not in known_teams:
            known_teams.append(display_name)

    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT OR IGNORE INTO teams (team_key, display_name, created_at)
            VALUES (?, ?, ?)
            """,
            teams,
        )
        conn.commit()


def insert_competitions(db_path: Path, df: pd.DataFrame) -> None:
    rows = [
        (row["competition"], row["country"], _now())
        for _, row in df[["competition", "country"]].drop_duplicates().iterrows()
    ]
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT OR IGNORE INTO competitions (name, country, created_at)
            VALUES (?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def get_team_map(db_path: Path) -> dict[str, int]:
    teams = read_table(db_path, "teams")
    return dict(zip(teams["team_key"], teams["team_id"]))


def get_competition_map(db_path: Path) -> dict[tuple[str, str], int]:
    competitions = read_table(db_path, "competitions")
    return {
        (row["name"], row["country"]): int(row["competition_id"])
        for _, row in competitions.iterrows()
    }


def build_match_rows(
    df: pd.DataFrame,
    team_map: dict[str, int],
    competition_map: dict[tuple[str, str], int],
) -> list[tuple[Any, ...]]:
    rows = []
    for _, row in df.iterrows():
        home_team = normalize_team_name(row["home_team"])
        away_team = normalize_team_name(row["away_team"])
        rows.append((
            row["date"].date().isoformat(),
            team_map[make_team_key(home_team)],
            team_map[make_team_key(away_team)],
            home_team,
            away_team,
            int(row["home_score"]),
            int(row["away_score"]),
            row["competition"],
            row["country"],
            int(row["neutral"]),
            row["season"],
            row["round"],
            row["city"],
            row["stadium"],
            row["home_coach"],
            row["away_coach"],
            row["home_manager"],
            row["away_manager"],
            competition_map[(row["competition"], row["country"])],
            _now(),
        ))
    return rows


def insert_matches(db_path: Path, rows: list[tuple[Any, ...]]) -> int:
    sql = """
        INSERT OR IGNORE INTO matches (
            date,
            home_team_id,
            away_team_id,
            home_team,
            away_team,
            home_score,
            away_score,
            competition,
            country,
            neutral,
            season,
            round,
            city,
            stadium,
            home_coach,
            away_coach,
            home_manager,
            away_manager,
            competition_id,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def load_matches(config_path: str | Path = "configs/default.yaml") -> int:
    config = load_config(config_path)
    db_path = get_config_path(
        config,
        "database_path",
        "database",
        "data/processed/football_intelligence.sqlite3",
    )
    csv_path = resolve_raw_matches_path(config)
    if not csv_path.exists():
        raise FileNotFoundError(f"Match CSV not found: {csv_path}")

    create_schema(db_path)
    matches_df = parse_matches(csv_path)
    insert_teams(db_path, matches_df)
    insert_competitions(db_path, matches_df)
    rows = build_match_rows(matches_df, get_team_map(db_path), get_competition_map(db_path))
    return insert_matches(db_path, rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load raw matches CSV into SQLite")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    inserted = load_matches(args.config)
    print(f"Loaded matches into database. Inserted {inserted} new match rows.")


if __name__ == "__main__":
    main()
