from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import safe_read_table


def event_coverage_available(db_path: str | Path) -> tuple[bool, str]:
    coverage = safe_read_table(db_path, "source_coverage_matrix")
    if coverage.empty:
        return False, "event coverage missing; momentum disabled"
    rows = coverage[
        coverage["data_type"].isin(["events", "passes", "shots"])
        & coverage["coverage_status"].isin(["available", "partial"])
    ]
    if rows.empty:
        return False, "event coverage missing; momentum disabled"
    return True, ""


def events_available_for_pre_match(
    *,
    event_match_id: int,
    target_match_id: int,
    event_match_date: str,
    target_match_date: str,
) -> bool:
    if int(event_match_id) == int(target_match_id):
        return False
    return str(event_match_date) < str(target_match_date)


def events_for_live_minute(events: pd.DataFrame, *, match_id: int, current_minute: float) -> pd.DataFrame:
    if events.empty:
        return events.copy()
    rows = events[events["match_id"].astype(str) == str(match_id)].copy()
    if "minute" not in rows.columns:
        return rows.iloc[0:0].copy()
    rows["minute"] = pd.to_numeric(rows["minute"], errors="coerce")
    return rows[rows["minute"].fillna(-1) <= float(current_minute)].copy()


def build_event_window_features(
    db_path: str | Path,
    *,
    match_id: int,
    current_minute: float,
    team_id: str | int | None = None,
    window_minutes: float = 10.0,
) -> pd.DataFrame:
    """Build live event-window features from events available up to current_minute."""
    available, warning = event_coverage_available(db_path)
    events = safe_read_table(db_path, "normalized_events")
    if not available or events.empty:
        return _disabled(warning or "event data missing")
    live_events = events_for_live_minute(events, match_id=match_id, current_minute=current_minute)
    if live_events.empty:
        return _disabled("no events available up to current minute")
    live_events["minute"] = pd.to_numeric(live_events["minute"], errors="coerce")
    recent_5 = live_events[live_events["minute"] >= float(current_minute) - 5.0]
    recent_10 = live_events[live_events["minute"] >= float(current_minute) - window_minutes]
    if team_id is not None:
        recent_5 = recent_5[recent_5["team_id"].astype(str) == str(team_id)]
        recent_10 = recent_10[recent_10["team_id"].astype(str) == str(team_id)]
    rows = [{
        "match_id": match_id,
        "team_id": None if team_id is None else str(team_id),
        "current_minute": float(current_minute),
        "events_used": int(len(recent_10)),
        "max_event_minute_used": float(live_events["minute"].max()),
        "shots_last_5_min": int((recent_5["event_type"] == "shot").sum()),
        "xg_last_10_min": _xg_sum(recent_10),
        "final_third_entries_last_10_min": int(recent_10.apply(_final_third_entry, axis=1).sum()),
        "progressive_passes_last_10_min": int(recent_10.apply(_progressive_pass, axis=1).sum()),
        "dangerous_possessions_last_10_min": int((recent_10["event_type"] == "shot").sum() + recent_10.apply(_final_third_entry, axis=1).sum()),
        "cards_recent": int((recent_5["event_type"] == "card").sum()),
        "substitution_recent": _recent_substitutions(db_path, match_id, current_minute, team_id),
        "event_count_last_10_min": int(len(recent_10)),
        "coordinate_coverage": float(_coordinate_coverage(recent_10)),
        "confidence_label": _confidence(recent_10),
        "missing_data_warning": "" if _coordinate_coverage(recent_10) > 0 else "event-count fallback only; coordinates missing",
        "feature_disabled": False,
    }]
    return pd.DataFrame(rows)


def _disabled(warning: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "feature_group": "event_window",
        "feature_disabled": True,
        "coverage_status": "missing",
        "confidence_label": "none",
        "missing_data_warning": warning,
    }])


def _xg_sum(events: pd.DataFrame) -> float:
    total = 0.0
    for _, row in events.iterrows():
        total += _source_xg(row.get("raw_event_json"))
    return float(total)


def _source_xg(raw_json: Any) -> float:
    try:
        raw = json.loads(raw_json) if isinstance(raw_json, str) else {}
    except json.JSONDecodeError:
        return 0.0
    candidates = [raw.get("xg"), raw.get("xG"), raw.get("expected_goals")]
    shot = raw.get("shot")
    if isinstance(shot, dict):
        candidates.extend([shot.get("statsbomb_xg"), shot.get("xg"), shot.get("xG")])
    for value in candidates:
        try:
            return 0.0 if value is None else float(value)
        except (TypeError, ValueError):
            continue
    return 0.0


def _progressive_pass(row: pd.Series) -> bool:
    return row.get("event_type") == "pass" and pd.notna(row.get("x")) and pd.notna(row.get("end_x")) and float(row["end_x"]) - float(row["x"]) >= 20.0


def _final_third_entry(row: pd.Series) -> bool:
    return pd.notna(row.get("x")) and pd.notna(row.get("end_x")) and float(row["x"]) < 80.0 <= float(row["end_x"])


def _coordinate_coverage(events: pd.DataFrame) -> float:
    if events.empty or "x" not in events.columns or "y" not in events.columns:
        return 0.0
    usable = events["x"].notna() & events["y"].notna()
    return float(usable.mean()) if len(events) else 0.0


def _confidence(events: pd.DataFrame) -> str:
    if events.empty:
        return "none"
    if _coordinate_coverage(events) > 0.8:
        return "medium"
    return "low"


def _recent_substitutions(db_path: str | Path, match_id: int, current_minute: float, team_id: str | int | None) -> int:
    substitutions = safe_read_table(db_path, "event_substitutions")
    if substitutions.empty:
        return 0
    rows = substitutions[substitutions["match_id"].astype(str) == str(match_id)].copy()
    if team_id is not None and "team_id" in rows.columns:
        rows = rows[rows["team_id"].astype(str) == str(team_id)]
    rows["minute"] = pd.to_numeric(rows["minute"], errors="coerce")
    rows = rows[(rows["minute"] <= float(current_minute)) & (rows["minute"] >= float(current_minute) - 5.0)]
    return int(len(rows))

