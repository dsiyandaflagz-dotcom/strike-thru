from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .ingestion_common import ensure_ingestion_ready, json_dumps, provenance_id, store_dataframe, utc_now
from .player_mapper import ProviderBackedPlayerMapper


def ingest_lineups(
    lineups: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
    player_mapper: ProviderBackedPlayerMapper | None = None,
) -> pd.DataFrame:
    """Ingest provider lineup records only when registry coverage allows it."""
    status, warning = ensure_ingestion_ready(db_path, source_id, "lineups", coverage_records)
    if status not in {"available", "partial"}:
        return pd.DataFrame([{"source_id": source_id, "coverage_status": status, "warning": warning, "disabled": True}])
    mapper = player_mapper or ProviderBackedPlayerMapper(db_path)
    raw_rows = lineups.to_dict(orient="records") if isinstance(lineups, pd.DataFrame) else list(lineups)
    rows = [_lineup_row(raw, source_id, match_id, mapper) for raw in raw_rows]
    store_dataframe(db_path, "event_lineups", rows)
    return pd.DataFrame(rows)


def _lineup_row(raw: Mapping[str, Any], source_id: str, match_id: int, mapper: ProviderBackedPlayerMapper) -> dict[str, Any]:
    player_id = _nested_value(raw, "player", "id") or raw.get("provider_player_id") or raw.get("player_id")
    player_name = _nested_value(raw, "player", "name") or raw.get("player_name") or raw.get("name")
    team_id = _nested_value(raw, "team", "id") or raw.get("team_id")
    team_name = _nested_value(raw, "team", "name") or raw.get("team_name")
    mapping = mapper.resolve(provider_name=source_id, provider_player_id=player_id, player_name=player_name, team=team_name)
    warning = "" if mapping.resolved else mapping.warning
    return {
        "source_id": source_id,
        "match_id": match_id,
        "team_id": _string_or_none(team_id),
        "player_id": mapping.canonical_player_id,
        "player_name": player_name,
        "lineup_role": raw.get("lineup_role") or raw.get("role") or ("starting_xi" if raw.get("starting", False) else "bench"),
        "position": raw.get("position") or raw.get("player_position"),
        "shirt_number": _string_or_none(raw.get("shirt_number") or raw.get("jersey_number")),
        "confidence_label": "high" if mapping.resolved else "low",
        "warning": warning,
        "raw_record_json": json_dumps(dict(raw)),
        "provenance_id": provenance_id("lineups_availability"),
        "created_at": utc_now(),
    }


def _nested_value(raw: Mapping[str, Any], key: str, nested_key: str) -> Any:
    value = raw.get(key)
    return value.get(nested_key) if isinstance(value, Mapping) else None


def _string_or_none(value: Any) -> str | None:
    return None if value is None else str(value)

