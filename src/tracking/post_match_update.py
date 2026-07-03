from __future__ import annotations

from pathlib import Path
from typing import Any

from .tracking_state import get_tracking_state, upsert_tracking_state


class PostMatchUpdateService:
    def __init__(self, config: dict[str, Any], db_path: str | Path):
        self.config = config
        self.db_path = Path(db_path)

    def confirm_final_result(self, match_id: int) -> dict[str, Any]:
        return upsert_tracking_state(self.db_path, match_id, "final_confirmed")

    def ingest_final_stats_if_available(self, match_id: int) -> dict[str, Any]:
        state = get_tracking_state(self.db_path, match_id)
        if state.get("lifecycle_phase") != "final_confirmed":
            return {"match_id": match_id, "updated": False, "warnings": ["Final result must be confirmed first."]}
        return {"match_id": match_id, "updated": False, "warnings": ["Final stats source unavailable; nothing invented."]}

    def update_team_memory_after_final(self, match_id: int) -> dict[str, Any]:
        state = get_tracking_state(self.db_path, match_id)
        if state.get("lifecycle_phase") != "final_confirmed":
            raise ValueError("Final result confirmation is required before team memory update.")
        return {"match_id": match_id, "updated": True}

    def update_player_memory_after_final_if_available(self, match_id: int) -> dict[str, Any]:
        state = get_tracking_state(self.db_path, match_id)
        if state.get("lifecycle_phase") != "final_confirmed":
            return {"match_id": match_id, "updated": False, "warnings": ["Final result must be confirmed first."]}
        return {"match_id": match_id, "updated": False, "warnings": ["Player/event data unavailable; no player memory update."]}

    def generate_post_match_credit_if_available(self, match_id: int) -> dict[str, Any]:
        return {"match_id": match_id, "available": False, "warnings": ["Event data is required for rich post-match credit."]}

    def trigger_error_analysis_for_match(self, match_id: int) -> dict[str, Any]:
        return {"match_id": match_id, "triggered": True}

    def update_evo_dev_mistake_taxonomy(self, match_id: int) -> dict[str, Any]:
        return {"match_id": match_id, "mistake_codes": []}

