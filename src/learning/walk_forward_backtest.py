from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
import yaml

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema
from ..ratings.elo_config import EloConfig, load_elo_config
from ..ratings.elo_engine import competition_weight, expected_home_score, goal_difference_multiplier


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def _now() -> str:
    return pd.Timestamp.utcnow().isoformat()


def _match_id(row: pd.Series, fallback: int) -> int:
    if "match_id" in row and not pd.isna(row["match_id"]):
        return int(row["match_id"])
    return fallback


def _sort_matches(matches: pd.DataFrame) -> pd.DataFrame:
    df = matches.copy()
    df["date"] = pd.to_datetime(df["date"], errors="raise")
    sort_columns = ["date"]
    if "kickoff_time" in df.columns:
        sort_columns.append("kickoff_time")
    sort_columns.extend(["home_team", "away_team"])
    return df.sort_values(sort_columns).reset_index(drop=True)


def _actual_result(home_score: int, away_score: int) -> tuple[float, int]:
    if home_score > away_score:
        return 1.0, 2
    if home_score < away_score:
        return 0.0, 0
    return 0.5, 1


def elo_baseline_probabilities(home_elo: float, away_elo: float, neutral: bool, config: EloConfig) -> dict[str, float]:
    expected_home = expected_home_score(home_elo, away_elo, neutral, config)
    draw_prob = 0.26
    home_win_prob = (1.0 - draw_prob) * expected_home
    away_win_prob = (1.0 - draw_prob) * (1.0 - expected_home)
    total = home_win_prob + draw_prob + away_win_prob
    return {
        "home_win_prob": float(home_win_prob / total),
        "draw_prob": float(draw_prob / total),
        "away_win_prob": float(away_win_prob / total),
    }


def _brier_score(probs: dict[str, float], result_label: int) -> float:
    actual = {
        "away_win_prob": 1.0 if result_label == 0 else 0.0,
        "draw_prob": 1.0 if result_label == 1 else 0.0,
        "home_win_prob": 1.0 if result_label == 2 else 0.0,
    }
    return float(sum((probs[key] - actual[key]) ** 2 for key in actual) / 3.0)


def _update_elo(
    ratings: dict[str, float],
    home_team: str,
    away_team: str,
    home_score: int,
    away_score: int,
    neutral: bool,
    competition: str,
    config: EloConfig,
) -> None:
    home_pre = ratings.get(home_team, config.starting_rating)
    away_pre = ratings.get(away_team, config.starting_rating)
    expected_home = expected_home_score(home_pre, away_pre, neutral, config)
    expected_away = 1.0 - expected_home
    actual_home, _ = _actual_result(home_score, away_score)
    actual_away = 1.0 - actual_home
    if actual_home == 0.5:
        actual_away = 0.5
    multiplier = goal_difference_multiplier(abs(home_score - away_score), config.max_goal_difference_multiplier)
    weight = competition_weight(competition, config)
    ratings[home_team] = home_pre + config.k_factor * weight * multiplier * (actual_home - expected_home)
    ratings[away_team] = away_pre + config.k_factor * weight * multiplier * (actual_away - expected_away)


def _insert_snapshot(
    conn,
    run_id: str,
    snapshot_date: str,
    state_json: str,
    created_at: str,
) -> int:
    cursor = conn.execute(
        """
        INSERT INTO walk_forward_state_snapshots (run_id, snapshot_date, state_json, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (run_id, snapshot_date, state_json, created_at),
    )
    return int(cursor.lastrowid)


def _insert_prediction(
    conn,
    run_id: str,
    match_id: int,
    state_snapshot_id: int,
    prediction_order: int,
    predicted_at: str,
    probs: dict[str, float],
) -> int:
    cursor = conn.execute(
        """
        INSERT INTO walk_forward_predictions (
            run_id,
            match_id,
            state_snapshot_id,
            prediction_order,
            predicted_at,
            home_win_prob,
            draw_prob,
            away_win_prob,
            expected_home_goals,
            expected_away_goals,
            result_revealed,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id,
            match_id,
            state_snapshot_id,
            prediction_order,
            predicted_at,
            probs["home_win_prob"],
            probs["draw_prob"],
            probs["away_win_prob"],
            1.35 + probs["home_win_prob"],
            1.05 + probs["away_win_prob"],
            0,
            predicted_at,
        ),
    )
    return int(cursor.lastrowid)


def _insert_error(
    conn,
    run_id: str,
    match_id: int,
    metric_name: str,
    metric_value: float,
    created_at: str,
) -> None:
    conn.execute(
        """
        INSERT INTO walk_forward_error_history (run_id, match_id, metric_name, metric_value, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (run_id, match_id, metric_name, metric_value, created_at),
    )


def run_walk_forward_backtest(
    db_path: str | Path,
    config: dict[str, Any] | None = None,
    run_id: str | None = None,
) -> pd.DataFrame:
    """Replay matches chronologically, saving predictions before result updates."""
    create_schema(db_path)
    config = config or {}
    elo_config = load_elo_config(config.get("elo", {}))
    run_id = run_id or f"walk_forward_{uuid4().hex[:12]}"
    matches = safe_read_table(db_path, "matches")
    if matches.empty:
        return pd.DataFrame()

    sorted_matches = _sort_matches(matches)
    ratings: dict[str, float] = {}
    prediction_rows: list[dict[str, Any]] = []

    with get_connection(db_path) as conn:
        for index, match in sorted_matches.iterrows():
            match_id = _match_id(match, index + 1)
            home_team = str(match["home_team"])
            away_team = str(match["away_team"])
            home_pre = ratings.get(home_team, elo_config.starting_rating)
            away_pre = ratings.get(away_team, elo_config.starting_rating)
            neutral = bool(int(match.get("neutral", 0) or 0))
            match_date = pd.to_datetime(match["date"]).date().isoformat()
            state = {
                "match_id": match_id,
                "ratings_before": {
                    home_team: home_pre,
                    away_team: away_pre,
                },
                "matches_revealed_before_prediction": index,
                "data_range_note": "uses all realistically available history before prediction date",
            }
            snapshot_created_at = _now()
            snapshot_id = _insert_snapshot(
                conn,
                run_id,
                match_date,
                json.dumps(state, sort_keys=True),
                snapshot_created_at,
            )
            probs = elo_baseline_probabilities(home_pre, away_pre, neutral, elo_config)
            predicted_at = _now()
            prediction_id = _insert_prediction(
                conn,
                run_id,
                match_id,
                snapshot_id,
                index + 1,
                predicted_at,
                probs,
            )
            home_score = int(match["home_score"])
            away_score = int(match["away_score"])
            _, result_label = _actual_result(home_score, away_score)
            _insert_error(conn, run_id, match_id, "brier_score", _brier_score(probs, result_label), _now())
            _update_elo(
                ratings,
                home_team,
                away_team,
                home_score,
                away_score,
                neutral,
                str(match.get("competition", "unknown") or "unknown"),
                elo_config,
            )
            prediction_rows.append({
                "prediction_id": prediction_id,
                "run_id": run_id,
                "match_id": match_id,
                "state_snapshot_id": snapshot_id,
                "prediction_order": index + 1,
                **probs,
                "predicted_at": predicted_at,
                "result_label": result_label,
            })
        conn.commit()

    return pd.DataFrame(prediction_rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run chronological walk-forward backtest")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    parser.add_argument("--run-id", default=None, help="Optional run id")
    args = parser.parse_args()
    config = load_config(args.config)
    predictions = run_walk_forward_backtest(get_database_path(config), config, args.run_id)
    print(f"Saved {len(predictions)} walk-forward predictions.")


if __name__ == "__main__":
    main()

