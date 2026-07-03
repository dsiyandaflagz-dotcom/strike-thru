from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, read_table
from ..database.schema import create_schema


NEUTRAL_DEFAULTS = {
    "last_5_points_per_game": 1.0,
    "last_10_points_per_game": 1.0,
    "last_5_goals_for": 0.0,
    "last_5_goals_against": 0.0,
    "last_10_goals_for": 0.0,
    "last_10_goals_against": 0.0,
    "clean_sheet_rate_last_5": 0.0,
    "clean_sheet_rate_last_10": 0.0,
    "failed_to_score_rate_last_5": 0.0,
    "failed_to_score_rate_last_10": 0.0,
    "home_form_points_per_game": 1.0,
    "away_form_points_per_game": 1.0,
    "neutral_form_points_per_game": 1.0,
    "recent_form_score": 0.0,
}

TEAM_FORM_COLUMNS = [
    "match_id",
    "date",
    "team_id",
    "team",
    "opponent",
    "is_home",
    "neutral",
    "last_5_points_per_game",
    "last_10_points_per_game",
    "last_5_goals_for",
    "last_5_goals_against",
    "last_10_goals_for",
    "last_10_goals_against",
    "clean_sheet_rate_last_5",
    "clean_sheet_rate_last_10",
    "failed_to_score_rate_last_5",
    "failed_to_score_rate_last_10",
    "home_form_points_per_game",
    "away_form_points_per_game",
    "neutral_form_points_per_game",
    "recent_form_score",
    "created_at",
]


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def _points_for(goals_for: int, goals_against: int) -> int:
    if goals_for > goals_against:
        return 3
    if goals_for == goals_against:
        return 1
    return 0


def _mean(values: list[float], default: float) -> float:
    return float(sum(values) / len(values)) if values else float(default)


def _window(history: list[dict[str, Any]], size: int) -> list[dict[str, Any]]:
    return history[-size:] if history else []


def _points_per_game(history: list[dict[str, Any]], default: float = 1.0) -> float:
    return _mean([float(item["points"]) for item in history], default)


def _goals_for(history: list[dict[str, Any]]) -> float:
    return _mean([float(item["goals_for"]) for item in history], 0.0)


def _goals_against(history: list[dict[str, Any]]) -> float:
    return _mean([float(item["goals_against"]) for item in history], 0.0)


def _rate(history: list[dict[str, Any]], predicate) -> float:
    if not history:
        return 0.0
    return float(sum(1 for item in history if predicate(item)) / len(history))


def _venue_ppg(history: list[dict[str, Any]], venue: str) -> float:
    return _points_per_game([item for item in history if item["venue"] == venue], 1.0)


def _features_from_history(history: list[dict[str, Any]]) -> dict[str, float]:
    if not history:
        return NEUTRAL_DEFAULTS.copy()

    last_5 = _window(history, 5)
    last_10 = _window(history, 10)
    last_5_ppg = _points_per_game(last_5)
    last_10_ppg = _points_per_game(last_10)
    return {
        "last_5_points_per_game": last_5_ppg,
        "last_10_points_per_game": last_10_ppg,
        "last_5_goals_for": _goals_for(last_5),
        "last_5_goals_against": _goals_against(last_5),
        "last_10_goals_for": _goals_for(last_10),
        "last_10_goals_against": _goals_against(last_10),
        "clean_sheet_rate_last_5": _rate(last_5, lambda item: item["goals_against"] == 0),
        "clean_sheet_rate_last_10": _rate(last_10, lambda item: item["goals_against"] == 0),
        "failed_to_score_rate_last_5": _rate(last_5, lambda item: item["goals_for"] == 0),
        "failed_to_score_rate_last_10": _rate(last_10, lambda item: item["goals_for"] == 0),
        "home_form_points_per_game": _venue_ppg(history, "home"),
        "away_form_points_per_game": _venue_ppg(history, "away"),
        "neutral_form_points_per_game": _venue_ppg(history, "neutral"),
        "recent_form_score": (last_5_ppg - 1.0) / 2.0,
    }


def _match_id(row: pd.Series, fallback: int) -> int:
    if "match_id" in row and not pd.isna(row["match_id"]):
        return int(row["match_id"])
    return fallback


def _team_id(row: pd.Series, key: str) -> int | None:
    value = row.get(key)
    return None if pd.isna(value) else int(value)


def calculate_team_form_features(matches: pd.DataFrame) -> pd.DataFrame:
    """Build per-team rolling form rows using only matches already played."""
    if matches.empty:
        return pd.DataFrame(columns=TEAM_FORM_COLUMNS)

    df = matches.copy()
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    df = df.sort_values(["date", "home_team", "away_team"]).reset_index(drop=True)
    histories: dict[str, list[dict[str, Any]]] = {}
    rows: list[dict[str, Any]] = []

    for index, match in df.iterrows():
        match_id = _match_id(match, index + 1)
        neutral = bool(int(match.get("neutral", 0) or 0))
        home_team = match["home_team"]
        away_team = match["away_team"]
        home_score = int(match["home_score"])
        away_score = int(match["away_score"])
        date = match["date"].date().isoformat()
        created_at = pd.Timestamp.utcnow().isoformat()

        for team, opponent, is_home, team_id in [
            (home_team, away_team, 1, _team_id(match, "home_team_id")),
            (away_team, home_team, 0, _team_id(match, "away_team_id")),
        ]:
            feature_values = _features_from_history(histories.get(team, []))
            rows.append({
                "match_id": match_id,
                "date": date,
                "team_id": team_id,
                "team": team,
                "opponent": opponent,
                "is_home": is_home,
                "neutral": int(neutral),
                **feature_values,
                "created_at": created_at,
            })

        home_venue = "neutral" if neutral else "home"
        away_venue = "neutral" if neutral else "away"
        histories.setdefault(home_team, []).append({
            "points": _points_for(home_score, away_score),
            "goals_for": home_score,
            "goals_against": away_score,
            "venue": home_venue,
        })
        histories.setdefault(away_team, []).append({
            "points": _points_for(away_score, home_score),
            "goals_for": away_score,
            "goals_against": home_score,
            "venue": away_venue,
        })

    return pd.DataFrame(rows, columns=TEAM_FORM_COLUMNS)


def write_team_form_features(db_path: str | Path, features: pd.DataFrame) -> int:
    if features.empty:
        return 0

    rows = [
        tuple(row[column] for column in TEAM_FORM_COLUMNS)
        for _, row in features.iterrows()
    ]
    placeholders = ", ".join(["?"] * len(TEAM_FORM_COLUMNS))
    columns = ", ".join(TEAM_FORM_COLUMNS)
    sql = f"INSERT OR REPLACE INTO team_form_features ({columns}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def write_rolling_form_features(db_path: str | Path, features: pd.DataFrame) -> int:
    if features.empty:
        return 0

    rows = [
        tuple(row[column] for column in TEAM_FORM_COLUMNS)
        for _, row in features.iterrows()
    ]
    placeholders = ", ".join(["?"] * len(TEAM_FORM_COLUMNS))
    columns = ", ".join(TEAM_FORM_COLUMNS)
    sql = f"INSERT OR REPLACE INTO rolling_form_features ({columns}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def generate_team_form_features(db_path: str | Path) -> pd.DataFrame:
    create_schema(db_path)
    matches = read_table(db_path, "matches")
    features = calculate_team_form_features(matches)
    write_team_form_features(db_path, features)
    write_rolling_form_features(db_path, features)
    return features


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate rolling team form features")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    features = generate_team_form_features(get_database_path(config))
    print(f"Generated {len(features)} team form feature rows.")


if __name__ == "__main__":
    main()
