from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from src.data.feature_provenance import event_derived_position_policy
from src.events.pitch_coordinates import normalize_coordinates
from src.events.provider_mappings import normalize_provider_name

from .ingestion_common import ensure_ingestion_ready, json_dumps, provenance_id, store_dataframe, utc_now, write_csv_report


def ingest_positional_snapshots(
    snapshots: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
    data_type: str = "tracking",
) -> pd.DataFrame:
    """Ingest tracking/360 snapshots; event-derived average positions stay low-confidence."""
    status, warning = ensure_ingestion_ready(db_path, source_id, data_type, coverage_records)
    if status not in {"available", "partial"}:
        return pd.DataFrame([{"source_id": source_id, "coverage_status": status, "warning": warning, "disabled": True}])
    raw_rows = snapshots.to_dict(orient="records") if isinstance(snapshots, pd.DataFrame) else list(snapshots)
    rows = [_snapshot_row(raw, source_id, match_id, data_type) for raw in raw_rows]
    store_dataframe(db_path, "positional_snapshots", rows)
    return pd.DataFrame(rows)


def positional_data_availability(source_id: str, data_type: str) -> dict[str, Any]:
    if data_type == "event_derived_average_position":
        policy = event_derived_position_policy()
        return {
            "source_id": source_id,
            "data_type": data_type,
            "coverage_status": "partial",
            "confidence_label": policy["confidence_label"],
            "is_tracking": False,
            "warning": policy["warning"],
        }
    return {
        "source_id": source_id,
        "data_type": data_type,
        "coverage_status": "available_or_partial",
        "confidence_label": "high" if data_type == "tracking" else "medium",
        "is_tracking": data_type == "tracking",
        "warning": "",
    }


def write_positional_data_coverage(rows: list[dict[str, Any]], path: str | Path = "reports/positional_data_coverage.csv") -> None:
    write_csv_report(path, rows, ["source_id", "data_type", "coverage_status", "confidence_label", "is_tracking", "warning"])


def _snapshot_row(raw: Mapping[str, Any], source_id: str, match_id: int, data_type: str) -> dict[str, Any]:
    provider = normalize_provider_name(source_id)
    xy = normalize_coordinates(raw.get("x", raw.get("player_x")), raw.get("y", raw.get("player_y")), provider=provider)
    ball_xy = normalize_coordinates(raw.get("ball_x"), raw.get("ball_y"), provider=provider)
    confidence = "high" if data_type == "tracking" else "medium"
    if data_type == "event_derived_average_position":
        confidence = "low"
    return {
        "source_id": source_id,
        "match_id": match_id,
        "provider_event_id": None if raw.get("provider_event_id") is None else str(raw.get("provider_event_id")),
        "player_id": None if raw.get("player_id") is None else str(raw.get("player_id")),
        "team_id": None if raw.get("team_id") is None else str(raw.get("team_id")),
        "x": xy.x,
        "y": xy.y,
        "ball_x": ball_xy.x,
        "ball_y": ball_xy.y,
        "frame_time": _float_or_none(raw.get("frame_time") or raw.get("timestamp")),
        "positional_confidence_label": confidence,
        "raw_record_json": json_dumps(dict(raw)),
        "provenance_id": provenance_id("tracking_availability" if data_type == "tracking" else "positional_freeze_frame_availability"),
        "created_at": utc_now(),
    }


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

