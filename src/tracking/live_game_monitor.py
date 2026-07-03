from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.data.fetching.source_fetcher import fetch_source
from src.database.db import safe_read_table, write_dataframe
from src.database.schema import create_schema


@dataclass(frozen=True)
class LiveSnapshot:
    match_id: int
    source_id: str
    fetched_at: str
    minute: int
    period: str
    status: str
    home_score: int = 0
    away_score: int = 0
    home_red_cards: int = 0
    away_red_cards: int = 0
    substitutions_count: int = 0
    shots_home: int | None = None
    shots_away: int | None = None
    xg_home: float | None = None
    xg_away: float | None = None
    event_count: int = 0
    raw_snapshot_path: str = ""
    provenance_id: str = ""
    confidence_label: str = "low"
    latency_seconds: float = 0.0
    is_stale: int = 0

    def to_row(self) -> dict[str, Any]:
        return asdict(self)


class LiveGameMonitor:
    def __init__(self, config: dict[str, Any], data_sources_config: dict[str, Any], db_path: str | Path):
        self.config = config
        self.data_sources_config = data_sources_config
        self.db_path = Path(db_path)
        create_schema(self.db_path)

    def detect_live_matches(self, as_of_time: str | None = None) -> pd.DataFrame:
        del as_of_time
        fixtures = safe_read_table(self.db_path, "tracked_fixtures")
        if fixtures.empty:
            return pd.DataFrame(columns=["match_id", "status", "live_tier", "warning"])
        live = fixtures[fixtures.get("status", pd.Series(dtype=str)).astype(str).str.lower().isin(["live", "in_play", "halftime"])]
        if live.empty:
            return pd.DataFrame(columns=["match_id", "status", "live_tier", "warning"])
        live = live.copy()
        live["live_tier"] = live["match_id"].map(lambda match_id: self.get_live_coverage_status(match_id)["tier"])
        return live

    def fetch_live_snapshot(self, match_id: int, *, dry_run: bool = False) -> LiveSnapshot | dict[str, Any]:
        source_name = _first_priority(self.config, "live_scores")
        result = fetch_source(source_name, self.data_sources_config, dry_run=dry_run)
        if dry_run or result.status not in {"fetched", "offline_cache_available", "dry_run_allowed"}:
            return {"match_id": match_id, "tier": 0, "status": "live unavailable", "warnings": result.warnings or ["No safe live source available."]}
        now = datetime.now(timezone.utc).isoformat()
        return LiveSnapshot(match_id=int(match_id), source_id=source_name, fetched_at=now, minute=0, period="pre", status="unavailable", raw_snapshot_path=result.raw_path or "", provenance_id=result.provenance_id or "")

    def validate_live_snapshot(self, snapshot: LiveSnapshot | dict[str, Any], current_minute: int | None = None) -> dict[str, Any]:
        if isinstance(snapshot, dict):
            return {"valid": False, "warnings": snapshot.get("warnings", ["Snapshot unavailable."])}
        if current_minute is not None and snapshot.minute > current_minute:
            return {"valid": False, "warnings": ["Live snapshot is after the current-minute cutoff."]}
        return {"valid": True, "warnings": []}

    def store_live_snapshot(self, snapshot: LiveSnapshot) -> None:
        write_dataframe(self.db_path, "live_match_snapshots", pd.DataFrame([snapshot.to_row()]))

    def mark_live_data_stale(self, match_id: int) -> dict[str, Any]:
        return {"match_id": match_id, "is_stale": True, "warning": "Live data is stale; confidence lowered."}

    def get_live_coverage_status(self, match_id: int) -> dict[str, Any]:
        del match_id
        source_name = _first_priority(self.config, "live_scores")
        result = fetch_source(source_name, self.data_sources_config, dry_run=True)
        if result.status != "dry_run_allowed":
            return {"tier": 0, "confidence_label": "none", "warnings": result.warnings or ["No safe live source available."]}
        return {"tier": 1, "confidence_label": "low", "warnings": ["Score/minute only unless event feed is configured."]}


def _first_priority(config: dict[str, Any], layer: str) -> str:
    return ((config.get("tracking", {}) or {}).get("source_priority", {}) or {}).get(layer, ["manual_csv"])[0]

