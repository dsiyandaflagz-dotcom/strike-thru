from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, read_table
from ..database.schema import create_schema
from .elo_config import EloConfig, load_elo_config


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def normalize_competition_key(value: str | None) -> str:
    if not value:
        return "unknown"
    return str(value).strip().lower().replace("-", "_").replace(" ", "_")


def competition_weight(competition: str | None, config: EloConfig) -> float:
    key = normalize_competition_key(competition)
    return float(config.competition_weights.get(key, config.competition_weights["unknown"]))


def goal_difference_multiplier(goal_difference: int, cap: float) -> float:
    if goal_difference <= 1:
        return 1.0
    return min(1.0 + (goal_difference - 1) * 0.25, cap)


def expected_home_score(home_elo: float, away_elo: float, neutral: bool, config: EloConfig) -> float:
    advantage = config.neutral_home_advantage if neutral else config.home_advantage
    adjusted_home_elo = home_elo + advantage
    return 1 / (1 + 10 ** ((away_elo - adjusted_home_elo) / 400))


def _match_id(row: pd.Series, fallback: int) -> int:
    if "match_id" in row and not pd.isna(row["match_id"]):
        return int(row["match_id"])
    return fallback


def _score_columns(matches: pd.DataFrame) -> tuple[str, str]:
    if {"home_score", "away_score"}.issubset(matches.columns):
        return "home_score", "away_score"
    return "home_goals", "away_goals"


def calculate_elo_history(matches: pd.DataFrame, config: EloConfig | None = None) -> pd.DataFrame:
    """Calculate chronological pre-match and post-match Elo history."""
    config = config or EloConfig()
    if matches.empty:
        return pd.DataFrame(columns=RATINGS_HISTORY_COLUMNS)

    home_score_col, away_score_col = _score_columns(matches)
    sorted_matches = matches.copy()
    sorted_matches["date"] = pd.to_datetime(sorted_matches["date"], errors="raise")
    sorted_matches = sorted_matches.sort_values(["date", "home_team", "away_team"]).reset_index(drop=True)

    teams = pd.concat([sorted_matches["home_team"], sorted_matches["away_team"]]).dropna().unique()
    ratings = {team: config.starting_rating for team in teams}
    rows: list[dict[str, Any]] = []

    for index, match in sorted_matches.iterrows():
        match_id = _match_id(match, index + 1)
        home_team = match["home_team"]
        away_team = match["away_team"]
        home_score = int(match[home_score_col])
        away_score = int(match[away_score_col])
        neutral = bool(int(match.get("neutral", 0) or 0))
        competition = str(match.get("competition", "unknown") or "unknown")

        home_pre = ratings.get(home_team, config.starting_rating)
        away_pre = ratings.get(away_team, config.starting_rating)
        expected_home = expected_home_score(home_pre, away_pre, neutral, config)
        expected_away = 1 - expected_home

        if home_score > away_score:
            actual_home, actual_away = 1.0, 0.0
        elif home_score < away_score:
            actual_home, actual_away = 0.0, 1.0
        else:
            actual_home, actual_away = 0.5, 0.5

        weight = competition_weight(competition, config)
        gd_multiplier = goal_difference_multiplier(
            abs(home_score - away_score),
            config.max_goal_difference_multiplier,
        )
        home_change = config.k_factor * weight * gd_multiplier * (actual_home - expected_home)
        away_change = config.k_factor * weight * gd_multiplier * (actual_away - expected_away)
        home_post = home_pre + home_change
        away_post = away_pre + away_change

        rows.append({
            "match_id": match_id,
            "date": match["date"].date().isoformat(),
            "team": home_team,
            "opponent": away_team,
            "is_home": 1,
            "neutral": int(neutral),
            "pre_match_elo": home_pre,
            "opponent_pre_match_elo": away_pre,
            "elo_difference": home_pre - away_pre,
            "post_match_elo": home_post,
            "elo_change": home_change,
            "result": actual_home,
            "competition": competition,
            "competition_weight": weight,
            "goal_difference_multiplier": gd_multiplier,
            "created_at": pd.Timestamp.utcnow().isoformat(),
        })
        rows.append({
            "match_id": match_id,
            "date": match["date"].date().isoformat(),
            "team": away_team,
            "opponent": home_team,
            "is_home": 0,
            "neutral": int(neutral),
            "pre_match_elo": away_pre,
            "opponent_pre_match_elo": home_pre,
            "elo_difference": away_pre - home_pre,
            "post_match_elo": away_post,
            "elo_change": away_change,
            "result": actual_away,
            "competition": competition,
            "competition_weight": weight,
            "goal_difference_multiplier": gd_multiplier,
            "created_at": pd.Timestamp.utcnow().isoformat(),
        })

        ratings[home_team] = home_post
        ratings[away_team] = away_post

    return pd.DataFrame(rows, columns=RATINGS_HISTORY_COLUMNS)


RATINGS_HISTORY_COLUMNS = [
    "match_id",
    "date",
    "team",
    "opponent",
    "is_home",
    "neutral",
    "pre_match_elo",
    "opponent_pre_match_elo",
    "elo_difference",
    "post_match_elo",
    "elo_change",
    "result",
    "competition",
    "competition_weight",
    "goal_difference_multiplier",
    "created_at",
]


def write_ratings_history(db_path: str | Path, ratings_history: pd.DataFrame) -> int:
    if ratings_history.empty:
        return 0

    rows = [
        tuple(row[column] for column in RATINGS_HISTORY_COLUMNS)
        for _, row in ratings_history.iterrows()
    ]
    placeholders = ", ".join(["?"] * len(RATINGS_HISTORY_COLUMNS))
    columns = ", ".join(RATINGS_HISTORY_COLUMNS)
    sql = f"INSERT OR REPLACE INTO ratings_history ({columns}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def build_current_ratings(ratings_history: pd.DataFrame) -> pd.DataFrame:
    """Derive one current rating row per team from the latest Elo history row."""
    if ratings_history.empty:
        return pd.DataFrame(columns=["team", "rating", "updated_at"])

    history = ratings_history.copy()
    history["date"] = pd.to_datetime(history["date"], errors="raise")
    latest = (
        history.sort_values(["team", "date", "match_id"])
        .groupby("team", as_index=False)
        .tail(1)
        .sort_values("team")
    )
    return pd.DataFrame({
        "team": latest["team"].tolist(),
        "rating": latest["post_match_elo"].astype(float).tolist(),
        "updated_at": pd.Timestamp.utcnow().isoformat(),
    })


def write_current_ratings(db_path: str | Path, current_ratings: pd.DataFrame) -> int:
    if current_ratings.empty:
        return 0

    rows = [
        (row["team"], float(row["rating"]), row["updated_at"])
        for _, row in current_ratings.iterrows()
    ]
    sql = """
        INSERT INTO current_ratings (team, rating, updated_at)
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


def generate_ratings_history(db_path: str | Path, config: EloConfig | None = None) -> pd.DataFrame:
    create_schema(db_path)
    matches = read_table(db_path, "matches")
    history = calculate_elo_history(matches, config)
    write_ratings_history(db_path, history)
    write_current_ratings(db_path, build_current_ratings(history))
    return history


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Custom Football Elo v1 ratings history")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    db_path = get_database_path(config)
    history = generate_ratings_history(db_path, load_elo_config(config.get("elo", {})))
    print(f"Generated {len(history)} ratings history rows.")


if __name__ == "__main__":
    main()
