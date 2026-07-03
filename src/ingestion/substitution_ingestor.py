from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .ingestion_common import ensure_ingestion_ready, json_dumps, provenance_id, store_dataframe, utc_now
from .player_mapper import ProviderBackedPlayerMapper


def ingest_substitutions(
    substitutions: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
    player_mapper: ProviderBackedPlayerMapper | None = None,
) -> pd.DataFrame:
    """Ingest substitution records as sourced event facts, with unresolved player warnings."""
    status, warning = ensure_ingestion_ready(db_path, source_id, "events", coverage_records)
    if status not in {"available", "partial"}:
        return pd.DataFrame([{"source_id": source_id, "coverage_status": status, "warning": warning, "disabled": True}])
    mapper = player_mapper or ProviderBackedPlayerMapper(db_path)
    raw_rows = substitutions.to_dict(orient="records") if isinstance(substitutions, pd.DataFrame) else list(substitutions)
    rows = [_substitution_row(raw, source_id, match_id, mapper) for raw in raw_rows]
    store_dataframe(db_path, "event_substitutions", rows)
    return pd.DataFrame(rows)


def _substitution_row(raw: Mapping[str, Any], source_id: str, match_id: int, mapper: ProviderBackedPlayerMapper) -> dict[str, Any]:
    team_id = _nested_value(raw, "team", "id") or raw.get("team_id")
    team_name = _nested_value(raw, "team", "name") or raw.get("team_name")
    on_mapping = mapper.resolve(
        provider_name=source_id,
        provider_player_id=raw.get("player_on_id") or _nested_value(raw, "player_on", "id"),
        player_name=raw.get("player_on_name") or _nested_value(raw, "player_on", "name"),
        team=team_name,
    )
    off_mapping = mapper.resolve(
        provider_name=source_id,
        provider_player_id=raw.get("player_off_id") or _nested_value(raw, "player_off", "id"),
        player_name=raw.get("player_off_name") or _nested_value(raw, "player_off", "name"),
        team=team_name,
    )
    warnings = [item.warning for item in (on_mapping, off_mapping) if not item.resolved and item.warning]
    return {
        "source_id": source_id,
        "match_id": match_id,
        "team_id": None if team_id is None else str(team_id),
        "player_on_id": on_mapping.canonical_player_id,
        "player_off_id": off_mapping.canonical_player_id,
        "minute": _float_or_none(raw.get("minute")),
        "second": _float_or_none(raw.get("second")),
        "reason": raw.get("reason"),
        "confidence_label": "high" if on_mapping.resolved and off_mapping.resolved else "low",
        "warning": "; ".join(warnings),
        "raw_record_json": json_dumps(dict(raw)),
        "provenance_id": provenance_id("substitutions_availability"),
        "created_at": utc_now(),
    }


def _nested_value(raw: Mapping[str, Any], key: str, nested_key: str) -> Any:
    value = raw.get(key)
    return value.get(nested_key) if isinstance(value, Mapping) else None


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

