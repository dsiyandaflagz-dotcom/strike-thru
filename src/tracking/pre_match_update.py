from __future__ import annotations

from pathlib import Path
from typing import Any

from .tracking_state import upsert_tracking_state


class PreMatchUpdateService:
    def __init__(self, config: dict[str, Any], db_path: str | Path):
        self.config = config
        self.db_path = Path(db_path)

    def refresh_pre_match_context(self, match_id: int) -> dict[str, Any]:
        return upsert_tracking_state(self.db_path, match_id, "pre_match_context_refresh", source_confidence_label="low")

    def update_fixture_status(self, match_id: int) -> dict[str, Any]:
        return upsert_tracking_state(self.db_path, match_id, "scheduled")

    def refresh_lineup_context_if_available(self, match_id: int) -> dict[str, Any]:
        return {"match_id": match_id, "available": False, "warnings": ["Lineup source unavailable; no lineup context invented."]}

    def refresh_team_context_if_available(self, match_id: int) -> dict[str, Any]:
        return {"match_id": match_id, "available": True, "warnings": []}

    def generate_pre_match_prediction_if_ready(self, match_id: int) -> dict[str, Any]:
        return upsert_tracking_state(self.db_path, match_id, "pre_match_prediction_ready", pre_match_prediction_id=f"pre-{match_id}")

    def record_missing_data_warnings(self, match_id: int) -> dict[str, Any]:
        return upsert_tracking_state(self.db_path, match_id, "pre_match_prediction_ready", missing_data_warnings_json="[\"advanced live context unavailable\"]")

