from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from src.events.pitch_coordinates import normalize_coordinates
from src.events.provider_harmonizer import harmonize_event
from src.events.provider_mappings import normalize_provider_name

from .ingestion_common import (
    ensure_ingestion_ready,
    event_available_for_prediction,
    insert_raw_event_record,
    json_dumps,
    provenance_id,
    store_dataframe,
    utc_now,
    write_csv_report,
)
from .player_mapper import ProviderBackedPlayerMapper


def ingest_event_data(
    events: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int | None = None,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
    player_mapper: ProviderBackedPlayerMapper | None = None,
) -> pd.DataFrame:
    status, warning = ensure_ingestion_ready(db_path, source_id, "events", coverage_records)
    if status not in {"available", "partial"}:
        return pd.DataFrame([{"source_id": source_id, "coverage_status": status, "warning": warning, "disabled": True}])
    mapper = player_mapper or ProviderBackedPlayerMapper(db_path)
    raw_rows = events.to_dict(orient="records") if isinstance(events, pd.DataFrame) else list(events)
    normalized_rows: list[dict[str, Any]] = []
    for raw in raw_rows:
        harmonized = harmonize_event(raw, provider=source_id, player_mapper=_MapperAdapter(mapper, source_id))
        provider_event_id = harmonized.provider_event_id
        provider_match_id = harmonized.provider_match_id
        insert_raw_event_record(
            db_path,
            source_id=source_id,
            provider_match_id=provider_match_id,
            provider_event_id=provider_event_id,
            match_id=match_id,
            raw_event=raw,
        )
        row = _normalized_event_row(harmonized.to_dict(), source_id=source_id, match_id=match_id)
        normalized_rows.append(row)
    store_dataframe(db_path, "normalized_events", normalized_rows)
    return pd.DataFrame(normalized_rows)


def _normalized_event_row(harmonized: dict[str, Any], *, source_id: str, match_id: int | None) -> dict[str, Any]:
    raw = harmonized["raw_event"]
    end_location = raw.get("pass", {}).get("end_location") if isinstance(raw.get("pass"), Mapping) else raw.get("end_location")
    end_x = end_y = None
    if isinstance(end_location, (list, tuple)) and len(end_location) >= 2:
        normalized_end = normalize_coordinates(
            end_location[0],
            end_location[1],
            provider=normalize_provider_name(source_id),
        )
        end_x, end_y = normalized_end.x, normalized_end.y
    return {
        "source_id": source_id,
        "provider_match_id": harmonized["provider_match_id"],
        "provider_event_id": harmonized["provider_event_id"],
        "match_id": match_id,
        "team_id": harmonized["team_id"],
        "player_id": harmonized["player_id"],
        "event_type": harmonized["event_type"],
        "minute": harmonized["minute"],
        "second": harmonized["second"],
        "period": int(raw.get("period", 1) or 1),
        "x": harmonized["x"],
        "y": harmonized["y"],
        "end_x": end_x,
        "end_y": end_y,
        "outcome": harmonized["outcome"],
        "raw_event_json": json_dumps(raw),
        "provenance_id": provenance_id(_event_feature_name(harmonized["event_type"])),
        "confidence_label": "medium" if harmonized["semantic_warnings"] else "high",
        "warnings": json_dumps(harmonized["semantic_warnings"]),
        "created_at": utc_now(),
    }


class _MapperAdapter:
    def __init__(self, mapper: ProviderBackedPlayerMapper, source_id: str) -> None:
        self.mapper = mapper
        self.source_id = source_id

    def resolve(self, name: str, provider_ids: dict[str, str] | None = None, team: str | None = None):
        provider_player_id = None
        if provider_ids:
            provider_player_id = provider_ids.get(self.source_id) or next(iter(provider_ids.values()))
        return self.mapper.resolve(
            provider_name=self.source_id,
            provider_player_id=provider_player_id,
            player_name=name,
            team=team,
        )


def event_data_available_for_pre_match_feature(
    *,
    event_match_id: int,
    target_match_id: int,
    event_match_date: str,
    target_match_date: str,
) -> bool:
    return event_available_for_prediction(
        event_match_id=event_match_id,
        target_match_id=target_match_id,
        event_match_date=event_match_date,
        target_match_date=target_match_date,
        mode="pre_match",
    )


def _event_feature_name(event_type: str) -> str:
    if event_type == "pass":
        return "passes_availability"
    if event_type == "shot":
        return "shots_availability"
    return "events_availability"


def write_event_source_coverage(rows: list[dict[str, Any]], path: str | Path = "reports/event_source_coverage.csv") -> None:
    write_csv_report(path, rows, ["source_id", "data_type", "coverage_status", "confidence_label", "limitations"])
