from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection, safe_read_table

from .event_window_features import build_event_window_features, event_coverage_available, events_available_for_pre_match


SAFETY_REPORT_PATH = Path("reports/live_momentum_safety_report.md")


def build_live_momentum_features(
    db_path: str | Path,
    *,
    match_id: int,
    current_minute: float,
    report_path: str | Path = SAFETY_REPORT_PATH,
) -> pd.DataFrame:
    """Build live momentum using only events up to current_minute."""
    available, warning = event_coverage_available(db_path)
    events = safe_read_table(db_path, "normalized_events")
    if not available or events.empty:
        frame = _disabled(warning or "event data missing; momentum disabled")
        _write_safety_report(frame, report_path)
        return frame
    match_events = events[events["match_id"].astype(str) == str(match_id)].copy()
    if match_events.empty:
        frame = _disabled("match event data missing; momentum disabled")
        _write_safety_report(frame, report_path)
        return frame
    match_events["minute"] = pd.to_numeric(match_events["minute"], errors="coerce")
    future = match_events[match_events["minute"] > float(current_minute)]
    team_ids = sorted(str(value) for value in match_events["team_id"].dropna().astype(str).unique())
    rows: list[dict[str, Any]] = []
    for team_id in team_ids:
        window = build_event_window_features(db_path, match_id=match_id, current_minute=current_minute, team_id=team_id)
        if window.empty or bool(window.iloc[0].get("feature_disabled", False)):
            continue
        pressure = float(window.iloc[0]["dangerous_possessions_last_10_min"]) + 0.5 * float(window.iloc[0]["event_count_last_10_min"])
        territory = float(window.iloc[0]["coordinate_coverage"]) * float(window.iloc[0]["final_third_entries_last_10_min"])
        momentum = float(min(1.0, (pressure + territory) / 12.0))
        rows.append({
            "match_id": match_id,
            "team_id": team_id,
            "current_minute": float(current_minute),
            "pressure_swing_score": pressure,
            "territory_swing_score": territory,
            "game_state_instability_score": min(1.0, float(current_minute) / 90.0),
            "momentum_value": momentum,
            "confidence_label": window.iloc[0]["confidence_label"],
            "events_used": int(window.iloc[0]["events_used"]),
            "max_event_minute_used": float(window.iloc[0]["max_event_minute_used"]),
            "future_events_excluded": int(len(future)),
            "missing_data_warning": window.iloc[0]["missing_data_warning"],
            "feature_disabled": False,
        })
    frame = pd.DataFrame(rows) if rows else _disabled("no team-level events available up to current minute")
    _store_momentum(db_path, frame, mode="live")
    _write_safety_report(frame, report_path)
    return frame


def build_pre_match_momentum_summaries(
    db_path: str | Path,
    *,
    target_match_id: int,
    target_match_date: str,
) -> pd.DataFrame:
    """Return previous-match momentum summaries only when they occurred before target match."""
    events = safe_read_table(db_path, "normalized_events")
    matches = safe_read_table(db_path, "matches")
    if events.empty or matches.empty:
        return _disabled("previous-match event data missing; pre-match momentum disabled")
    rows: list[dict[str, Any]] = []
    for match_id, group in events.groupby("match_id"):
        match_dates = matches[matches["match_id"].astype(str) == str(match_id)]
        if match_dates.empty:
            continue
        event_date = str(match_dates.iloc[0]["date"])
        if not events_available_for_pre_match(
            event_match_id=int(match_id),
            target_match_id=target_match_id,
            event_match_date=event_date,
            target_match_date=target_match_date,
        ):
            continue
        for team_id, team_events in group.groupby("team_id", dropna=True):
            rows.append({
                "source_match_id": int(match_id),
                "target_match_id": int(target_match_id),
                "team_id": str(team_id),
                "previous_match_event_count": int(len(team_events)),
                "previous_match_shots": int((team_events["event_type"] == "shot").sum()),
                "previous_match_final_third_entries": int(team_events.apply(lambda row: pd.notna(row.get("x")) and float(row.get("x") or 0) >= 80.0, axis=1).sum()),
                "confidence_label": "medium" if (team_events["x"].notna() & team_events["y"].notna()).any() else "low",
                "missing_data_warning": "",
                "feature_disabled": False,
            })
    return pd.DataFrame(rows) if rows else _disabled("no previous event matches available before target date")


def _disabled(warning: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "feature_group": "momentum",
        "feature_disabled": True,
        "coverage_status": "missing",
        "confidence_label": "none",
        "missing_data_warning": warning,
    }])


def _store_momentum(db_path: str | Path, frame: pd.DataFrame, *, mode: str) -> None:
    if frame.empty or bool(frame.iloc[0].get("feature_disabled", False)):
        return
    created_at = pd.Timestamp.utcnow().isoformat()
    with get_connection(db_path) as conn:
        feature_rows: list[tuple[Any, ...]] = []
        snapshot_rows: list[tuple[Any, ...]] = []
        for _, row in frame.iterrows():
            for feature_name in ["pressure_swing_score", "territory_swing_score", "game_state_instability_score"]:
                feature_rows.append((
                    int(row["match_id"]),
                    row["team_id"],
                    feature_name,
                    float(row[feature_name]),
                    mode,
                    row["missing_data_warning"],
                    created_at,
                ))
            snapshot_rows.append((
                int(row["match_id"]),
                float(row["current_minute"]),
                row["team_id"],
                float(row["momentum_value"]),
                row["missing_data_warning"],
                created_at,
            ))
        conn.executemany(
            """
            INSERT INTO momentum_features
                (match_id, team_id, feature_name, feature_value, mode, missing_data_warning, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            feature_rows,
        )
        conn.executemany(
            """
            INSERT INTO live_momentum_snapshots
                (match_id, minute, team_id, momentum_value, missing_data_warning, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            snapshot_rows,
        )
        conn.commit()


def _write_safety_report(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Live Momentum Safety Report", ""]
    if frame.empty or bool(frame.iloc[0].get("feature_disabled", False)):
        lines.append(f"Momentum disabled: {frame.iloc[0].get('missing_data_warning', 'unknown') if not frame.empty else 'no rows'}")
    else:
        lines.append("Live momentum uses only events with minute <= current_minute.")
        lines.append(f"Max event minute used: {frame['max_event_minute_used'].max()}")
        lines.append(f"Future events excluded: {int(frame['future_events_excluded'].sum())}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")

