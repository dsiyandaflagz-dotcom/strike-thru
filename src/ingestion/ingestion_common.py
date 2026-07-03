from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from src.data.feature_provenance import provenance_for_feature, save_feature_provenance
from src.data.source_registry import validate_source
from src.database.db import get_connection, safe_read_table
from src.database.schema import create_schema


SUPPORTED_EVENT_SOURCES = {
    "statsbomb_open_data",
    "statsbombpy",
    "wyscout_public_event_dataset",
    "metrica_sample_tracking_data",
    "soccerdata",
    "worldfootballR",
    "understat",
    "manual_csv",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def json_dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str)


def validate_registered_source(source_id: str, required_layer: str | None = None) -> None:
    record = validate_source(source_id)
    if source_id not in SUPPORTED_EVENT_SOURCES:
        raise ValueError(f"Source {source_id} is not configured for Prompt 20 event/player ingestion.")
    if required_layer and required_layer not in record.data_layers_supported:
        raise ValueError(f"Source {source_id} does not declare support for {required_layer}.")


def coverage_allows_ingestion(
    source_id: str,
    data_type: str,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
) -> tuple[bool, str, str]:
    if coverage_records is None:
        record = validate_source(source_id)
        if data_type in record.data_layers_supported:
            return True, "partial", "No matrix row supplied; registry support treated as partial with warning."
        return False, "missing", f"{source_id} does not support {data_type}."
    rows = coverage_records.to_dict(orient="records") if isinstance(coverage_records, pd.DataFrame) else list(coverage_records)
    matching = [
        row for row in rows
        if str(row.get("source_id")) == source_id and str(row.get("data_type")) in {data_type, "events", "passes", "shots", "tracking", "lineups", "substitutions"}
    ]
    if not matching:
        return False, "missing", f"No coverage audit row for {source_id}:{data_type}."
    best = matching[0]
    status = str(best.get("coverage_status", "missing"))
    return status in {"available", "partial"}, status, str(best.get("limitations", ""))


def ensure_ingestion_ready(
    db_path: str | Path,
    source_id: str,
    data_type: str,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
) -> tuple[str, str]:
    validate_registered_source(source_id, None)
    allowed, status, warning = coverage_allows_ingestion(source_id, data_type, coverage_records)
    if not allowed:
        return status, warning
    create_schema(db_path)
    save_feature_provenance(db_path)
    return status, warning


def insert_raw_event_record(
    db_path: str | Path,
    *,
    source_id: str,
    provider_match_id: str | None,
    provider_event_id: str | None,
    match_id: int | None,
    raw_event: Mapping[str, Any],
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO raw_event_records
                (source_id, provider_match_id, provider_event_id, match_id, raw_event_json, ingested_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (source_id, provider_match_id, provider_event_id, match_id, json_dumps(dict(raw_event)), utc_now()),
        )
        conn.commit()
        return int(cursor.lastrowid)


def store_dataframe(db_path: str | Path, table_name: str, rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    frame = pd.DataFrame(rows)
    with get_connection(db_path) as conn:
        before = conn.total_changes
        frame.to_sql(table_name, conn, if_exists="append", index=False)
        conn.commit()
        return conn.total_changes - before


def provenance_id(feature_name: str) -> str:
    return provenance_for_feature(feature_name).feature_name


def event_available_for_prediction(
    *,
    event_match_id: int,
    target_match_id: int,
    event_match_date: str,
    target_match_date: str,
    mode: str = "pre_match",
    event_minute: float | None = None,
    current_minute: float | None = None,
) -> bool:
    if mode == "live":
        return event_match_id == target_match_id and event_minute is not None and current_minute is not None and event_minute <= current_minute
    if event_match_id == target_match_id:
        return False
    return str(event_match_date) < str(target_match_date)


def write_csv_report(path: str | Path, rows: list[dict[str, Any]], columns: list[str] | None = None) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(target, index=False)


def source_coverage_rows(db_path: str | Path, source_id: str | None = None) -> list[dict[str, Any]]:
    coverage = safe_read_table(db_path, "source_coverage_matrix")
    if coverage.empty:
        return []
    if source_id:
        coverage = coverage[coverage["source_id"] == source_id]
    return coverage.to_dict(orient="records")
