from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema
from ..entity_resolution.manager_mapper import make_manager_key, normalize_manager_name


NEUTRAL_MANAGER_DEFAULT = 1.0
TRANSITION_WINDOW_MATCHES = 10

MANAGER_CHANGE_FEATURE_COLUMNS = [
    "match_id",
    "date",
    "team_id",
    "team",
    "manager_id",
    "manager_name",
    "feature_available_date",
    "manager_changed_recently",
    "matches_since_manager_change",
    "days_since_manager_change",
    "manager_first_3_games_record_before_match",
    "manager_first_5_games_record_before_match",
    "manager_first_10_games_record_before_match",
    "manager_historical_points_per_game_before_match",
    "manager_historical_goal_difference_before_match",
    "team_form_before_manager_change",
    "team_form_since_manager_change_before_match",
    "manager_bounce_signal",
    "manager_settling_period_signal",
    "days_since_change",
    "matches_since_change",
    "feature_value",
    "missing_data_warning",
    "created_at",
]


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def _match_id(row: pd.Series, fallback: int) -> int:
    if "match_id" in row and not pd.isna(row["match_id"]):
        return int(row["match_id"])
    return fallback


def _team_id(row: pd.Series, key: str) -> int | None:
    value = row.get(key)
    return None if pd.isna(value) else int(value)


def _manager_name(row: pd.Series, prefix: str) -> str:
    for column in (f"{prefix}_manager", f"{prefix}_coach"):
        if column in row and not pd.isna(row[column]):
            normalized = normalize_manager_name(str(row[column]))
            if normalized:
                return normalized
    return ""


def _points_for(goals_for: int, goals_against: int) -> int:
    if goals_for > goals_against:
        return 3
    if goals_for == goals_against:
        return 1
    return 0


def _ppg(results: list[dict[str, Any]], default: float = NEUTRAL_MANAGER_DEFAULT) -> float:
    if not results:
        return float(default)
    return float(sum(float(item["points"]) for item in results) / len(results))


def _goal_diff_per_game(results: list[dict[str, Any]]) -> float:
    if not results:
        return 0.0
    return float(sum(float(item["goal_difference"]) for item in results) / len(results))


def _history_record(points: int, goals_for: int, goals_against: int) -> dict[str, Any]:
    return {
        "points": points,
        "goal_difference": goals_for - goals_against,
        "goals_for": goals_for,
        "goals_against": goals_against,
    }


def _sort_matches(matches: pd.DataFrame) -> pd.DataFrame:
    df = matches.copy()
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    sort_columns = ["date"]
    if "kickoff_time" in df.columns:
        sort_columns.append("kickoff_time")
    sort_columns.extend(["home_team", "away_team"])
    return df.sort_values(sort_columns).reset_index(drop=True)


def _manager_id(manager_name: str) -> int | None:
    key = make_manager_key(manager_name)
    if not key:
        return None
    return abs(hash(key)) % 2_000_000_000


def calculate_manager_change_features(
    matches: pd.DataFrame,
    transition_window_matches: int = TRANSITION_WINDOW_MATCHES,
) -> pd.DataFrame:
    """Build manager-change features using only results before each match."""
    if matches.empty:
        return pd.DataFrame(columns=MANAGER_CHANGE_FEATURE_COLUMNS)

    sorted_matches = _sort_matches(matches)
    team_histories: dict[str, list[dict[str, Any]]] = {}
    manager_histories: dict[str, list[dict[str, Any]]] = {}
    tenures: dict[str, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []

    for index, match in sorted_matches.iterrows():
        match_id = _match_id(match, index + 1)
        match_date = match["date"]
        match_date_iso = match_date.date().isoformat()
        created_at = pd.Timestamp.utcnow().isoformat()

        teams = [
            (
                match["home_team"],
                _team_id(match, "home_team_id"),
                _manager_name(match, "home"),
                int(match["home_score"]),
                int(match["away_score"]),
            ),
            (
                match["away_team"],
                _team_id(match, "away_team_id"),
                _manager_name(match, "away"),
                int(match["away_score"]),
                int(match["home_score"]),
            ),
        ]

        for team, team_id, manager_name, goals_for, goals_against in teams:
            warning = ""
            manager_key = make_manager_key(manager_name)
            if not manager_key:
                warning = "manager_missing_neutral_defaults_used"
                tenure_matches: list[dict[str, Any]] = []
                historical_manager_matches: list[dict[str, Any]] = []
                start_date = match_date
                pre_change_form = NEUTRAL_MANAGER_DEFAULT
            else:
                current = tenures.get(team)
                if current is None or current["manager_key"] != manager_key:
                    current = {
                        "manager_key": manager_key,
                        "manager_name": manager_name,
                        "start_date": match_date,
                        "matches": [],
                        "pre_change_form": _ppg(team_histories.get(team, [])[-5:]),
                    }
                    tenures[team] = current
                tenure_matches = list(current["matches"])
                historical_manager_matches = list(manager_histories.get(manager_key, []))
                start_date = current["start_date"]
                pre_change_form = float(current["pre_change_form"])

            matches_since_change = len(tenure_matches)
            days_since_change = int((match_date - start_date).days)
            first_3 = _ppg(tenure_matches[:3])
            first_5 = _ppg(tenure_matches[:5])
            first_10 = _ppg(tenure_matches[:10])
            manager_historical_ppg = _ppg(historical_manager_matches)
            manager_historical_gd = _goal_diff_per_game(historical_manager_matches)
            since_change_ppg = _ppg(tenure_matches)
            changed_recently = int(bool(manager_key) and matches_since_change < transition_window_matches)
            bounce_signal = 1.0 if matches_since_change > 0 and since_change_ppg > pre_change_form else 0.0
            settling_signal = 1.0 if bool(manager_key) and matches_since_change < 5 else 0.0

            rows.append({
                "match_id": match_id,
                "date": match_date_iso,
                "team_id": team_id,
                "team": team,
                "manager_id": _manager_id(manager_name),
                "manager_name": manager_name,
                "feature_available_date": match_date_iso,
                "manager_changed_recently": changed_recently,
                "matches_since_manager_change": matches_since_change,
                "days_since_manager_change": days_since_change,
                "manager_first_3_games_record_before_match": first_3,
                "manager_first_5_games_record_before_match": first_5,
                "manager_first_10_games_record_before_match": first_10,
                "manager_historical_points_per_game_before_match": manager_historical_ppg,
                "manager_historical_goal_difference_before_match": manager_historical_gd,
                "team_form_before_manager_change": pre_change_form,
                "team_form_since_manager_change_before_match": since_change_ppg,
                "manager_bounce_signal": bounce_signal,
                "manager_settling_period_signal": settling_signal,
                "days_since_change": days_since_change,
                "matches_since_change": matches_since_change,
                "feature_value": changed_recently,
                "missing_data_warning": warning,
                "created_at": created_at,
            })

        # Reveal result only after both teams' pre-match manager features exist.
        for team, _, manager_name, goals_for, goals_against in teams:
            record = _history_record(_points_for(goals_for, goals_against), goals_for, goals_against)
            team_histories.setdefault(team, []).append(record)
            manager_key = make_manager_key(manager_name)
            if manager_key:
                manager_histories.setdefault(manager_key, []).append(record)
                tenures.setdefault(team, {
                    "manager_key": manager_key,
                    "manager_name": manager_name,
                    "start_date": match_date,
                    "matches": [],
                    "pre_change_form": NEUTRAL_MANAGER_DEFAULT,
                })
                tenures[team]["matches"].append(record)

    features = pd.DataFrame(rows, columns=MANAGER_CHANGE_FEATURE_COLUMNS)
    numeric_columns = [
        "manager_changed_recently",
        "matches_since_manager_change",
        "days_since_manager_change",
        "manager_first_3_games_record_before_match",
        "manager_first_5_games_record_before_match",
        "manager_first_10_games_record_before_match",
        "manager_historical_points_per_game_before_match",
        "manager_historical_goal_difference_before_match",
        "team_form_before_manager_change",
        "team_form_since_manager_change_before_match",
        "manager_bounce_signal",
        "manager_settling_period_signal",
        "days_since_change",
        "matches_since_change",
        "feature_value",
    ]
    for column in numeric_columns:
        features[column] = pd.to_numeric(features[column], errors="coerce").fillna(0.0)
    return features


def write_manager_change_features(db_path: str | Path, features: pd.DataFrame) -> int:
    if features.empty:
        return 0
    rows = [tuple(row[column] for column in MANAGER_CHANGE_FEATURE_COLUMNS) for _, row in features.iterrows()]
    placeholders = ", ".join(["?"] * len(MANAGER_CHANGE_FEATURE_COLUMNS))
    columns = ", ".join(MANAGER_CHANGE_FEATURE_COLUMNS)
    sql = f"INSERT OR REPLACE INTO manager_change_features ({columns}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def generate_manager_change_features(db_path: str | Path, config: dict[str, Any] | None = None) -> pd.DataFrame:
    create_schema(db_path)
    config = config or {}
    matches = safe_read_table(db_path, "matches")
    settings = config.get("manager_change_features", {})
    features = calculate_manager_change_features(
        matches,
        int(settings.get("transition_window_matches", TRANSITION_WINDOW_MATCHES)),
    )
    write_manager_change_features(db_path, features)
    return features


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate no-leakage manager-change features")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    features = generate_manager_change_features(get_database_path(config), config)
    print(f"Generated {len(features)} manager-change feature rows.")


if __name__ == "__main__":
    main()

