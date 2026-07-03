from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection, safe_read_table

from .line_breaking_passes import build_line_breaking_pass_features
from .passing_features import aggregate_passing_lower_resolution_features, build_passing_features


REPORT_PATH = Path("reports/player_value_report.csv")


def build_player_value_features(db_path: str | Path, report_path: str | Path = REPORT_PATH) -> pd.DataFrame:
    """Create conservative player-value proxy rows from available sourced evidence."""
    stats = safe_read_table(db_path, "player_match_stats")
    lineups = safe_read_table(db_path, "event_lineups")
    events = safe_read_table(db_path, "normalized_events")
    passing = build_passing_features(db_path)
    line_breaking = build_line_breaking_pass_features(db_path)
    aggregate_passing = aggregate_passing_lower_resolution_features(db_path)

    player_keys = _collect_player_keys(stats, lineups, events, passing, line_breaking, aggregate_passing)
    if not player_keys:
        frame = pd.DataFrame([{
            "feature_disabled": True,
            "missing_data_warning": "player evidence missing; player value disabled",
            "confidence_label": "none",
        }])
        _write(frame, report_path)
        return frame

    rows = []
    for match_id, player_id in sorted(player_keys):
        evidence = _evidence_for_player(match_id, player_id, stats, lineups, events, passing, line_breaking, aggregate_passing)
        score = _score(evidence)
        confidence = _confidence(evidence)
        warning = "" if confidence != "low" else "limited sourced evidence; player value proxy downgraded"
        rows.append({
            "match_id": match_id,
            "player_id": player_id,
            "player_minutes_last_n": evidence["minutes"],
            "player_goal_contribution_rate": evidence["goal_contribution_rate"],
            "player_xg_contribution_rate": evidence["xg_contribution_rate"],
            "player_progressive_pass_rate": evidence["progressive_pass_rate"],
            "player_backward_pass_rate": evidence["backward_pass_rate"],
            "player_final_third_entry_rate": evidence["final_third_entry_rate"],
            "player_line_breaking_pass_rate": evidence["line_breaking_pass_rate"],
            "player_defensive_event_rate": evidence["defensive_event_rate"],
            "player_aggression_score": evidence["aggression_score"],
            "player_availability_score": evidence["availability_score"],
            "player_value_proxy_score": score,
            "confidence_label": confidence,
            "missing_data_warning": warning,
        })
    frame = pd.DataFrame(rows)
    _store_player_values(db_path, frame)
    _write(frame, report_path)
    return frame


def _collect_player_keys(*frames: pd.DataFrame) -> set[tuple[int, str]]:
    keys: set[tuple[int, str]] = set()
    for frame in frames:
        if frame.empty or "match_id" not in frame.columns or "player_id" not in frame.columns:
            continue
        for _, row in frame.dropna(subset=["match_id", "player_id"]).iterrows():
            try:
                keys.add((int(row["match_id"]), str(row["player_id"])))
            except (TypeError, ValueError):
                continue
    return keys


def _evidence_for_player(
    match_id: int,
    player_id: str,
    stats: pd.DataFrame,
    lineups: pd.DataFrame,
    events: pd.DataFrame,
    passing: pd.DataFrame,
    line_breaking: pd.DataFrame,
    aggregate_passing: pd.DataFrame,
) -> dict[str, float]:
    player_stats = _player_match_rows(stats, match_id, player_id)
    player_events = _player_match_rows(events, match_id, player_id)
    player_passing = _player_match_rows(passing, match_id, player_id)
    player_line_breaking = _player_match_rows(line_breaking, match_id, player_id)
    player_aggregate = _player_match_rows(aggregate_passing.rename(columns={"entity_id": "player_id"}), match_id, player_id)

    goals = _stat_value(player_stats, "goals")
    assists = _stat_value(player_stats, "assists")
    minutes = _stat_value(player_stats, "minutes")
    if minutes == 0.0 and not lineups.empty:
        lineup_rows = _player_match_rows(lineups, match_id, player_id)
        minutes = 90.0 if not lineup_rows.empty and str(lineup_rows.iloc[0].get("lineup_role", "")).lower() in {"starting_xi", "starter", "starting"} else 0.0
    shots = float((player_events["event_type"] == "shot").sum()) if "event_type" in player_events else 0.0
    xg = _stat_value(player_stats, "xg")
    defensive_events = float(player_events["event_type"].isin(["tackle", "interception", "pressure", "clearance", "block"]).sum()) if "event_type" in player_events else 0.0
    aggression = float(player_events["event_type"].isin(["foul", "card"]).sum()) if "event_type" in player_events else 0.0
    progressive = _first_value(player_passing, "player_progressive_pass_rate", _aggregate_rate(player_aggregate, "progressive_passes", "passes_attempted"))
    backward = _first_value(player_passing, "player_backward_pass_rate", 0.0)
    final_third = _first_value(player_passing, "player_final_third_entry_rate", 0.0)
    line_break_rate = _first_value(player_line_breaking, "player_line_breaking_pass_rate", 0.0)
    minutes_denominator = max(minutes, 90.0)
    return {
        "minutes": minutes,
        "goal_contribution_rate": (goals + assists) / minutes_denominator,
        "xg_contribution_rate": (xg + shots * 0.0) / minutes_denominator,
        "progressive_pass_rate": progressive,
        "backward_pass_rate": backward,
        "final_third_entry_rate": final_third,
        "line_breaking_pass_rate": line_break_rate,
        "defensive_event_rate": defensive_events / minutes_denominator,
        "aggression_score": min(1.0, aggression / 3.0),
        "availability_score": min(1.0, minutes / 90.0),
    }


def _score(evidence: dict[str, float]) -> float:
    return float(max(0.0, min(1.0,
        0.35 * evidence["availability_score"]
        + 12.0 * evidence["goal_contribution_rate"]
        + 6.0 * evidence["xg_contribution_rate"]
        + 0.15 * evidence["progressive_pass_rate"]
        + 0.10 * evidence["final_third_entry_rate"]
        + 0.10 * evidence["line_breaking_pass_rate"]
        + 4.0 * evidence["defensive_event_rate"]
        - 0.08 * evidence["aggression_score"]
    )))


def _confidence(evidence: dict[str, float]) -> str:
    if evidence["minutes"] < 30.0:
        return "low"
    if evidence["minutes"] < 180.0:
        return "medium"
    return "high"


def _player_match_rows(frame: pd.DataFrame, match_id: int, player_id: str) -> pd.DataFrame:
    if frame.empty or "match_id" not in frame.columns or "player_id" not in frame.columns:
        return pd.DataFrame()
    return frame[(frame["match_id"].astype(str) == str(match_id)) & (frame["player_id"].astype(str) == str(player_id))]


def _stat_value(frame: pd.DataFrame, stat_name: str) -> float:
    if frame.empty or "stat_name" not in frame.columns or "stat_value" not in frame.columns:
        return 0.0
    values = pd.to_numeric(frame[frame["stat_name"] == stat_name]["stat_value"], errors="coerce").dropna()
    return float(values.sum()) if not values.empty else 0.0


def _first_value(frame: pd.DataFrame, column: str, default: float) -> float:
    if frame.empty or column not in frame.columns:
        return default
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    return float(values.iloc[0]) if not values.empty else default


def _aggregate_rate(frame: pd.DataFrame, numerator_name: str, denominator_name: str) -> float:
    numerator = _stat_value(frame, numerator_name)
    denominator = _stat_value(frame, denominator_name)
    return float(numerator / denominator) if denominator else 0.0


def _store_player_values(db_path: str | Path, frame: pd.DataFrame) -> None:
    rows = [
        (
            row["player_id"],
            int(row["match_id"]),
            float(row["player_value_proxy_score"]),
            row["missing_data_warning"],
            pd.Timestamp.utcnow().isoformat(),
        )
        for _, row in frame.iterrows()
        if "player_value_proxy_score" in frame.columns
    ]
    if not rows:
        return
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO player_match_values
                (player_id, match_id, value, missing_data_warning, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def _write(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)

