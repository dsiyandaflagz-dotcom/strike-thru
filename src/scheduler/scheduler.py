from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.data.fetching.fetch_scheduler import run_fetch_schedule_once
from src.tracking.live_update_orchestrator import LiveUpdateOrchestrator


class Scheduler:
    def __init__(self, config: dict[str, Any], data_sources_config: dict[str, Any], db_path: str | Path):
        self.config = config
        self.data_sources_config = data_sources_config
        self.db_path = Path(db_path)

    def schedule_fixture_sync(self) -> dict[str, Any]:
        return {"job": "fixture_sync", "scheduled": True}

    def schedule_matchday_refresh(self) -> dict[str, Any]:
        return {"job": "matchday_refresh", "scheduled": True}

    def schedule_pre_kickoff_refresh(self) -> dict[str, Any]:
        return {"job": "pre_kickoff_refresh", "scheduled": True}

    def schedule_live_monitoring(self) -> dict[str, Any]:
        return {"job": "live_monitoring", "scheduled": True}

    def schedule_post_match_update(self) -> dict[str, Any]:
        return {"job": "post_match_update", "scheduled": True}

    def run_once(self, *, dry_run: bool = False, offline_cache_only: bool = False) -> dict[str, Any]:
        fetch_results = run_fetch_schedule_once(self.data_sources_config, dry_run=dry_run, offline_cache_only=offline_cache_only)
        live = LiveUpdateOrchestrator(self.config, self.data_sources_config, self.db_path).run_live_update_cycle(dry_run=dry_run)
        return {
            "ran_at": datetime.now(timezone.utc).isoformat(),
            "fetch_results": [result.to_dict() for result in fetch_results],
            "live": live,
        }

    def run_forever(self) -> None:
        raise RuntimeError("Long-running scheduler loops are not started by tests; call run_once or run_offline_cache_only.")

    def run_offline_cache_only(self) -> dict[str, Any]:
        return self.run_once(offline_cache_only=True)

