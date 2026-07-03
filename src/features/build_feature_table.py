from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema
from ..ratings.elo_config import load_elo_config
from ..ratings.team_elo_engine import generate_team_elo_history
from .team_form import NEUTRAL_DEFAULTS, generate_team_form_features


IDENTITY_COLUMNS = [
    "match_id",
    "date",
    "home_team",
    "away_team",
    "competition",
    "country",
    "neutral",
]

TARGET_COLUMNS = [
    "result_label",
    "home_win",
    "draw",
    "away_win",
    "home_score",
    "away_score",
]

MODEL_FEATURE_COLUMNS = [
    "home_pre_match_elo",
    "away_pre_match_elo",
    "elo_difference",
    "home_recent_elo_change",
    "away_recent_elo_change",
    "home_last_5_points_per_game",
    "away_last_5_points_per_game",
    "home_last_10_points_per_game",
    "away_last_10_points_per_game",
    "home_last_5_goals_for",
    "away_last_5_goals_for",
    "home_last_5_goals_against",
    "away_last_5_goals_against",
    "home_clean_sheet_rate_last_5",
    "away_clean_sheet_rate_last_5",
    "home_failed_to_score_rate_last_5",
    "away_failed_to_score_rate_last_5",
    "home_advantage_applies",
    "competition_weight",
    "encoded_competition",
    "encoded_country",
    "home_manager_change_days",
    "away_manager_change_days",
    "home_manager_change_matches",
    "away_manager_change_matches",
    "home_manager_change_known",
    "away_manager_change_known",
    "data_coverage_score",
    "missing_advanced_data_warning",
]

METADATA_COLUMNS = ["missing_data_warnings", "created_at"]

FEATURE_ROW_COLUMNS = IDENTITY_COLUMNS + TARGET_COLUMNS + MODEL_FEATURE_COLUMNS + METADATA_COLUMNS


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def get_processed_feature_path(config: dict[str, Any]) -> Path:
    return Path(config.get("processed_feature_path", "data/processed/feature_rows.csv"))


def _result_targets(home_score: int, away_score: int) -> dict[str, int]:
    if home_score > away_score:
        return {"result_label": 2, "home_win": 1, "draw": 0, "away_win": 0}
    if home_score < away_score:
        return {"result_label": 0, "home_win": 0, "draw": 0, "away_win": 1}
    return {"result_label": 1, "home_win": 0, "draw": 1, "away_win": 0}


def _encoded_maps(matches: pd.DataFrame) -> tuple[dict[str, int], dict[str, int]]:
    competitions = sorted(matches["competition"].fillna("unknown").astype(str).unique())
    countries = sorted(matches["country"].fillna("unknown").astype(str).unique())
    return (
        {value: index for index, value in enumerate(competitions)},
        {value: index for index, value in enumerate(countries)},
    )


def _latest_previous_elo_change(history: pd.DataFrame, team: str, before_date: pd.Timestamp) -> float:
    previous = history[(history["team"] == team) & (pd.to_datetime(history["date"]) < before_date)]
    if previous.empty:
        return 0.0
    return float(previous.sort_values("date").iloc[-1]["elo_change"])


def _rating_row(history: pd.DataFrame, match_id: int, team: str) -> pd.Series | None:
    rows = history[(history["match_id"] == match_id) & (history["team"] == team)]
    if rows.empty:
        return None
    return rows.iloc[0]


def _form_row(forms: pd.DataFrame, match_id: int, team: str) -> pd.Series | None:
    rows = forms[(forms["match_id"] == match_id) & (forms["team"] == team)]
    if rows.empty:
        return None
    return rows.iloc[0]


def _form_value(form: pd.Series | None, column: str) -> float:
    if form is None or column not in form or pd.isna(form[column]):
        return float(NEUTRAL_DEFAULTS[column])
    return float(form[column])


def _manager_change_row(
    manager_features: pd.DataFrame,
    match_id: int,
    team_id: int | None,
    match_date: pd.Timestamp,
) -> pd.Series | None:
    if manager_features.empty or team_id is None:
        return None
    rows = manager_features[
        (manager_features["match_id"] == match_id)
        & (manager_features["team_id"] == team_id)
    ]
    if "feature_available_date" in rows.columns:
        available_dates = pd.to_datetime(rows["feature_available_date"], errors="coerce")
        rows = rows[available_dates.isna() | (available_dates <= match_date)]
    if rows.empty:
        return None
    return rows.iloc[0]


def _manager_change_values(row: pd.Series | None) -> dict[str, float]:
    if row is None:
        return {
            "days": 0.0,
            "matches": 0.0,
            "known": 0.0,
        }
    return {
        "days": float(row.get("days_since_change", 0.0) or 0.0),
        "matches": float(row.get("matches_since_change", 0.0) or 0.0),
        "known": 1.0,
    }


def _data_coverage(
    home_rating: pd.Series | None,
    away_rating: pd.Series | None,
    home_form: pd.Series | None,
    away_form: pd.Series | None,
) -> float:
    pieces = [home_rating is not None, away_rating is not None, home_form is not None, away_form is not None]
    return float(sum(pieces) / len(pieces))


def _missing_data_warnings(
    home_rating: pd.Series | None,
    away_rating: pd.Series | None,
    home_form: pd.Series | None,
    away_form: pd.Series | None,
    home_manager_change: dict[str, float],
    away_manager_change: dict[str, float],
) -> str:
    warnings = ["advanced_data_missing_neutral_defaults_used"]
    if home_rating is None:
        warnings.append("home_pre_match_elo_defaulted")
    if away_rating is None:
        warnings.append("away_pre_match_elo_defaulted")
    if home_form is None:
        warnings.append("home_rolling_form_defaulted")
    if away_form is None:
        warnings.append("away_rolling_form_defaulted")
    if not home_manager_change["known"]:
        warnings.append("home_manager_change_missing")
    if not away_manager_change["known"]:
        warnings.append("away_manager_change_missing")
    return ";".join(warnings)


def build_feature_table(
    matches: pd.DataFrame,
    ratings_history: pd.DataFrame,
    team_form_features: pd.DataFrame,
    manager_change_features: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Build one pre-match feature row per match with targets kept separate."""
    if matches.empty:
        return pd.DataFrame(columns=FEATURE_ROW_COLUMNS)

    df = matches.copy()
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    df = df.sort_values(["date", "home_team", "away_team"]).reset_index(drop=True)
    ratings = ratings_history.copy()
    forms = team_form_features.copy()
    manager_features = manager_change_features.copy() if manager_change_features is not None else pd.DataFrame()
    if not ratings.empty:
        ratings["date"] = pd.to_datetime(ratings["date"], errors="raise")

    competition_map, country_map = _encoded_maps(df)
    rows: list[dict[str, Any]] = []

    for _, match in df.iterrows():
        match_id = int(match["match_id"])
        home_team = match["home_team"]
        away_team = match["away_team"]
        home_score = int(match["home_score"])
        away_score = int(match["away_score"])
        neutral = int(match["neutral"])
        match_date = match["date"]
        home_rating = _rating_row(ratings, match_id, home_team)
        away_rating = _rating_row(ratings, match_id, away_team)
        home_form = _form_row(forms, match_id, home_team)
        away_form = _form_row(forms, match_id, away_team)
        home_team_id = int(match["home_team_id"]) if "home_team_id" in match and not pd.isna(match["home_team_id"]) else None
        away_team_id = int(match["away_team_id"]) if "away_team_id" in match and not pd.isna(match["away_team_id"]) else None
        home_manager_change = _manager_change_values(
            _manager_change_row(manager_features, match_id, home_team_id, match_date)
        )
        away_manager_change = _manager_change_values(
            _manager_change_row(manager_features, match_id, away_team_id, match_date)
        )
        home_pre_elo = float(home_rating["pre_match_elo"]) if home_rating is not None else 1500.0
        away_pre_elo = float(away_rating["pre_match_elo"]) if away_rating is not None else 1500.0
        competition_weight = (
            float(home_rating["competition_weight"])
            if home_rating is not None
            else 1.0
        )

        rows.append({
            "match_id": match_id,
            "date": match_date.date().isoformat(),
            "home_team": home_team,
            "away_team": away_team,
            "competition": match["competition"],
            "country": match["country"],
            "neutral": neutral,
            **_result_targets(home_score, away_score),
            "home_score": home_score,
            "away_score": away_score,
            "home_pre_match_elo": home_pre_elo,
            "away_pre_match_elo": away_pre_elo,
            "elo_difference": home_pre_elo - away_pre_elo,
            "home_recent_elo_change": _latest_previous_elo_change(ratings, home_team, match_date),
            "away_recent_elo_change": _latest_previous_elo_change(ratings, away_team, match_date),
            "home_last_5_points_per_game": _form_value(home_form, "last_5_points_per_game"),
            "away_last_5_points_per_game": _form_value(away_form, "last_5_points_per_game"),
            "home_last_10_points_per_game": _form_value(home_form, "last_10_points_per_game"),
            "away_last_10_points_per_game": _form_value(away_form, "last_10_points_per_game"),
            "home_last_5_goals_for": _form_value(home_form, "last_5_goals_for"),
            "away_last_5_goals_for": _form_value(away_form, "last_5_goals_for"),
            "home_last_5_goals_against": _form_value(home_form, "last_5_goals_against"),
            "away_last_5_goals_against": _form_value(away_form, "last_5_goals_against"),
            "home_clean_sheet_rate_last_5": _form_value(home_form, "clean_sheet_rate_last_5"),
            "away_clean_sheet_rate_last_5": _form_value(away_form, "clean_sheet_rate_last_5"),
            "home_failed_to_score_rate_last_5": _form_value(home_form, "failed_to_score_rate_last_5"),
            "away_failed_to_score_rate_last_5": _form_value(away_form, "failed_to_score_rate_last_5"),
            "home_advantage_applies": 0 if neutral else 1,
            "competition_weight": competition_weight,
            "encoded_competition": competition_map[str(match["competition"])],
            "encoded_country": country_map[str(match["country"])],
            "home_manager_change_days": home_manager_change["days"],
            "away_manager_change_days": away_manager_change["days"],
            "home_manager_change_matches": home_manager_change["matches"],
            "away_manager_change_matches": away_manager_change["matches"],
            "home_manager_change_known": home_manager_change["known"],
            "away_manager_change_known": away_manager_change["known"],
            "data_coverage_score": _data_coverage(home_rating, away_rating, home_form, away_form),
            "missing_advanced_data_warning": 1,
            "missing_data_warnings": _missing_data_warnings(
                home_rating,
                away_rating,
                home_form,
                away_form,
                home_manager_change,
                away_manager_change,
            ),
            "created_at": pd.Timestamp.utcnow().isoformat(),
        })

    features = pd.DataFrame(rows, columns=FEATURE_ROW_COLUMNS)
    for column in MODEL_FEATURE_COLUMNS:
        features[column] = pd.to_numeric(features[column], errors="coerce").fillna(0.0)
    return features


def write_feature_rows(db_path: str | Path, features: pd.DataFrame) -> int:
    if features.empty:
        return 0

    rows = [tuple(row[column] for column in FEATURE_ROW_COLUMNS) for _, row in features.iterrows()]
    placeholders = ", ".join(["?"] * len(FEATURE_ROW_COLUMNS))
    columns = ", ".join(FEATURE_ROW_COLUMNS)
    sql = f"INSERT OR REPLACE INTO feature_rows ({columns}) VALUES ({placeholders})"
    with get_connection(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        conn.commit()
        return conn.total_changes - before


def generate_feature_table(
    db_path: str | Path,
    output_csv_path: str | Path = "data/processed/feature_rows.csv",
    config: dict[str, Any] | None = None,
) -> pd.DataFrame:
    config = config or {}
    create_schema(db_path)
    matches = safe_read_table(db_path, "matches")
    ratings = safe_read_table(db_path, "team_elo_history")
    if ratings.empty:
        ratings = safe_read_table(db_path, "ratings_history")
    forms = safe_read_table(db_path, "rolling_form_features")
    if forms.empty:
        forms = safe_read_table(db_path, "team_form_features")
    manager_features = safe_read_table(db_path, "manager_change_features")
    expected_rating_rows = len(matches) * 2
    if len(ratings) < expected_rating_rows:
        ratings = generate_team_elo_history(db_path, load_elo_config(config.get("elo", {})))
    if len(forms) < expected_rating_rows:
        forms = generate_team_form_features(db_path)

    features = build_feature_table(matches, ratings, forms, manager_features)
    write_feature_rows(db_path, features)
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    features.to_csv(output_path, index=False)
    return features


def main() -> None:
    parser = argparse.ArgumentParser(description="Build model-ready pre-match feature table")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    features = generate_feature_table(
        get_database_path(config),
        get_processed_feature_path(config),
        config,
    )
    print(f"Generated {len(features)} feature rows.")


if __name__ == "__main__":
    main()
