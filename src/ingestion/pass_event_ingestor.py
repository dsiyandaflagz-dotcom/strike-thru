from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .event_data_ingestor import ingest_event_data
from .ingestion_common import ensure_ingestion_ready, json_dumps, provenance_id, store_dataframe, utc_now, write_csv_report


def ingest_pass_events(
    events: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int | None = None,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Ingest event-level passes; aggregate passing stats must use a separate path."""
    rows = events.to_dict(orient="records") if isinstance(events, pd.DataFrame) else list(events)
    normalized = ingest_event_data(rows, source_id=source_id, db_path=db_path, match_id=match_id, coverage_records=coverage_records)
    if normalized.empty or "event_type" not in normalized.columns:
        return normalized
    normalized = normalized[normalized["event_type"] == "pass"].copy()
    normalized["pass_recipient_warning"] = [
        "" if _has_recipient(raw) else "Pass recipient missing from source event."
        for raw in rows[: len(normalized)]
    ]
    return normalized


def ingest_aggregate_passing_stats(
    stats: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int | None = None,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Store aggregate passing as aggregate stats, never as raw pass events."""
    status, warning = ensure_ingestion_ready(db_path, source_id, "aggregate_passing", coverage_records)
    if status not in {"available", "partial"}:
        return pd.DataFrame([{"source_id": source_id, "coverage_status": status, "warning": warning, "disabled": True}])
    raw_rows = stats.to_dict(orient="records") if isinstance(stats, pd.DataFrame) else list(stats)
    rows: list[dict[str, Any]] = []
    for raw in raw_rows:
        entity_type = str(raw.get("entity_type") or ("player" if raw.get("player_id") else "team"))
        entity_id = raw.get("entity_id") or raw.get("player_id") or raw.get("team_id")
        for key, value in raw.items():
            if key in {"entity_type", "entity_id", "player_id", "team_id", "match_id"}:
                continue
            numeric = _float_or_none(value)
            if numeric is None:
                continue
            rows.append({
                "source_id": source_id,
                "match_id": match_id if match_id is not None else raw.get("match_id"),
                "entity_type": entity_type,
                "entity_id": None if entity_id is None else str(entity_id),
                "stat_name": key,
                "stat_value": numeric,
                "confidence_label": "medium",
                "raw_record_json": json_dumps(dict(raw)),
                "provenance_id": provenance_id("passes_availability"),
                "created_at": utc_now(),
            })
    store_dataframe(db_path, "aggregate_player_or_team_stats", rows)
    return pd.DataFrame(rows)


def write_passing_data_coverage(rows: list[dict[str, Any]], path: str | Path = "reports/passing_data_coverage.csv") -> None:
    write_csv_report(path, rows, ["source_id", "data_type", "coverage_status", "confidence_label", "limitations"])


def _has_recipient(raw: Mapping[str, Any]) -> bool:
    pass_detail = raw.get("pass")
    if isinstance(pass_detail, Mapping) and (pass_detail.get("recipient") or pass_detail.get("recipient_id")):
        return True
    return bool(raw.get("recipient") or raw.get("recipient_id") or raw.get("pass_recipient"))


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

