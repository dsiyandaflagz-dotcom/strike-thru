from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import safe_read_table


PASSING_REPORT_PATH = Path("reports/passing_feature_coverage.csv")


def passing_source_available(
    db_path: str | Path,
    *,
    require_event_level: bool = True,
) -> tuple[bool, str]:
    """Return whether pass features can use event-level pass provenance."""
    coverage = safe_read_table(db_path, "source_coverage_matrix")
    if coverage.empty:
        return False, "missing_pass_source_coverage"
    data_types = {"passes", "events"} if require_event_level else {"passes", "events", "aggregate_passing"}
    rows = coverage[
        coverage["data_type"].isin(data_types)
        & coverage["coverage_status"].isin(["available", "partial"])
    ]
    if rows.empty:
        return False, "passing data missing; passing features disabled"
    if require_event_level and not set(rows["data_type"]).intersection({"passes", "events"}):
        return False, "event-level pass data missing; aggregate passing is lower resolution"
    return True, ""


def build_passing_features(
    db_path: str | Path,
    *,
    min_passes: int = 5,
    report_path: str | Path = PASSING_REPORT_PATH,
) -> pd.DataFrame:
    """Build player passing rates from normalized pass events, never from invented data."""
    available, warning = passing_source_available(db_path, require_event_level=True)
    events = safe_read_table(db_path, "normalized_events")
    if not available or events.empty or "event_type" not in events.columns:
        frame = _disabled_frame(warning or "event-level pass events missing")
        _write_report(frame, report_path)
        return frame
    passes = events[events["event_type"] == "pass"].copy()
    if passes.empty:
        frame = _disabled_frame("event-level pass events missing")
        _write_report(frame, report_path)
        return frame

    rows: list[dict[str, Any]] = []
    for (match_id, player_id), group in passes.groupby(["match_id", "player_id"], dropna=False):
        if pd.isna(player_id):
            continue
        total = len(group)
        progressive = group.apply(_is_progressive, axis=1).sum()
        backward = group.apply(_is_backward, axis=1).sum()
        lateral = group.apply(_is_lateral, axis=1).sum()
        final_third = group.apply(_is_final_third_entry, axis=1).sum()
        confidence = "high" if total >= min_passes else "low"
        rows.append({
            "match_id": match_id,
            "player_id": player_id,
            "pass_count": int(total),
            "player_progressive_pass_rate": float(progressive / total),
            "player_backward_pass_rate": float(backward / total),
            "player_lateral_pass_rate": float(lateral / total),
            "player_final_third_entry_rate": float(final_third / total),
            "player_pass_preference_confidence": confidence,
            "missing_data_warning": "" if confidence == "high" else "low pass sample; preference downgraded",
            "feature_disabled": False,
            "provenance_id": "passes_availability",
        })
    frame = pd.DataFrame(rows)
    _write_report(frame if not frame.empty else _disabled_frame("no mappable pass players"), report_path)
    return frame


def aggregate_passing_lower_resolution_features(db_path: str | Path) -> pd.DataFrame:
    """Return aggregate passing stats labelled lower confidence."""
    aggregate = safe_read_table(db_path, "aggregate_player_or_team_stats")
    if aggregate.empty:
        return _disabled_frame("aggregate passing data missing")
    passing = aggregate[aggregate["provenance_id"] == "passes_availability"].copy()
    if passing.empty:
        return _disabled_frame("aggregate passing data missing")
    passing["confidence_label"] = "low_resolution"
    passing["missing_data_warning"] = "aggregate passing only; not raw pass events"
    return passing


def _disabled_frame(warning: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "feature_group": "passing",
        "feature_disabled": True,
        "coverage_status": "missing",
        "confidence_label": "none",
        "missing_data_warning": warning,
    }])


def _write_report(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)


def _is_progressive(row: pd.Series) -> bool:
    return pd.notna(row.get("x")) and pd.notna(row.get("end_x")) and float(row["end_x"]) - float(row["x"]) >= 20.0


def _is_backward(row: pd.Series) -> bool:
    return pd.notna(row.get("x")) and pd.notna(row.get("end_x")) and float(row["end_x"]) < float(row["x"]) - 5.0


def _is_lateral(row: pd.Series) -> bool:
    return pd.notna(row.get("x")) and pd.notna(row.get("end_x")) and abs(float(row["end_x"]) - float(row["x"])) <= 5.0


def _is_final_third_entry(row: pd.Series) -> bool:
    return pd.notna(row.get("x")) and pd.notna(row.get("end_x")) and float(row["x"]) < 80.0 <= float(row["end_x"])

