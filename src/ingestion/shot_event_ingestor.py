from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .event_data_ingestor import ingest_event_data


def ingest_shot_events(
    events: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    source_id: str,
    db_path: str | Path,
    match_id: int | None = None,
    coverage_records: list[Mapping[str, Any]] | pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Ingest shot events and preserve source xG only when it exists."""
    rows = events.to_dict(orient="records") if isinstance(events, pd.DataFrame) else list(events)
    normalized = ingest_event_data(rows, source_id=source_id, db_path=db_path, match_id=match_id, coverage_records=coverage_records)
    if normalized.empty or "event_type" not in normalized.columns:
        return normalized
    normalized = normalized[normalized["event_type"] == "shot"].copy()
    source_xg = [_source_xg(raw) for raw in rows[: len(normalized)]]
    normalized["source_xg"] = source_xg
    normalized["xg_warning"] = ["" if value is not None else "Source xG unavailable; no xG invented." for value in source_xg]
    return normalized


def _source_xg(raw: Mapping[str, Any]) -> float | None:
    candidates: list[Any] = [raw.get("xg"), raw.get("xG"), raw.get("expected_goals")]
    shot_detail = raw.get("shot")
    if isinstance(shot_detail, Mapping):
        candidates.extend([shot_detail.get("statsbomb_xg"), shot_detail.get("xg"), shot_detail.get("xG")])
    for value in candidates:
        try:
            return None if value is None else float(value)
        except (TypeError, ValueError):
            continue
    return None

