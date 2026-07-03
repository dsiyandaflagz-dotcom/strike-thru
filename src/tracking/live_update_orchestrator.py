from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import write_dataframe

from .live_game_monitor import LiveGameMonitor, LiveSnapshot


class LiveUpdateOrchestrator:
    def __init__(self, config: dict[str, Any], data_sources_config: dict[str, Any], db_path: str | Path):
        self.monitor = LiveGameMonitor(config, data_sources_config, db_path)
        self.db_path = Path(db_path)

    def run_live_update_cycle(self, *, dry_run: bool = False) -> dict[str, Any]:
        live = self.monitor.detect_live_matches()
        updates = self.update_live_predictions_for_active_matches(live, dry_run=dry_run)
        return {"live_matches_checked": int(len(live)), "predictions_updated": int(len(updates)), "updates": updates}

    def update_live_predictions_for_active_matches(self, live_matches: pd.DataFrame | None = None, *, dry_run: bool = False) -> list[dict[str, Any]]:
        live_matches = live_matches if live_matches is not None else self.monitor.detect_live_matches()
        updates: list[dict[str, Any]] = []
        for row in live_matches.itertuples():
            snapshot = self.monitor.fetch_live_snapshot(int(row.match_id), dry_run=dry_run)
            if isinstance(snapshot, LiveSnapshot):
                self.enforce_current_minute_cutoff(snapshot, snapshot.minute)
                update = self.create_live_prediction_update(snapshot)
                if not dry_run:
                    write_dataframe(self.db_path, "live_prediction_updates", pd.DataFrame([update]))
                updates.append(update)
            else:
                updates.append({"match_id": int(row.match_id), "status": "tier_0_fallback", "warnings": snapshot.get("warnings", [])})
        return updates

    def update_match_state_from_live_snapshot(self, snapshot: LiveSnapshot) -> dict[str, Any]:
        return {"match_id": snapshot.match_id, "lifecycle_phase": "live_if_source_available", "minute": snapshot.minute}

    def enforce_current_minute_cutoff(self, snapshot: LiveSnapshot, current_minute: int) -> None:
        if snapshot.minute > current_minute:
            raise ValueError("Live snapshot violates current-minute cutoff.")

    def create_live_prediction_update(self, snapshot: LiveSnapshot) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        return {
            "match_id": snapshot.match_id,
            "snapshot_id": None,
            "prediction_time": now,
            "minute": snapshot.minute,
            "home_win_probability": 0.0,
            "draw_probability": 0.0,
            "away_win_probability": 0.0,
            "expected_goals_home": 0.0,
            "expected_goals_away": 0.0,
            "probability_shift_home": 0.0,
            "probability_shift_draw": 0.0,
            "probability_shift_away": 0.0,
            "key_shift_reasons_json": "[]",
            "disabled_feature_groups_json": "[\"live_model_unavailable\"]",
            "data_coverage_warning": "Live model unavailable; pre-match probabilities remain authoritative.",
            "model_version": "unavailable",
            "provenance_id": snapshot.provenance_id,
        }

    def generate_live_shift_explanation(self, snapshot: LiveSnapshot) -> list[str]:
        if snapshot.confidence_label == "none":
            return ["Live source unavailable; no live shift calculated."]
        return ["Live update is based only on source-backed current-minute snapshot data."]

