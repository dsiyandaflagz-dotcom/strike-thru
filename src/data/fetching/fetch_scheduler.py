from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from .source_fetcher import FetchResult, fetch_all_sources


@dataclass
class FetchScheduleItem:
    source_name: str
    interval_seconds: int
    enabled: bool = True
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    last_status: str = "not_run"
    failure_count: int = 0
    warnings: list[str] = field(default_factory=list)

    def due(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        if not self.enabled:
            return False
        return self.next_run_at is None or now >= self.next_run_at

    def record(self, result: FetchResult, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        self.last_run_at = now
        self.next_run_at = now + timedelta(seconds=self.interval_seconds)
        self.last_status = result.status
        self.warnings.extend(result.warnings)
        if result.status in {"fetched", "dry_run_allowed", "offline_cache_available"}:
            self.failure_count = 0
        else:
            self.failure_count += 1


def build_schedule(config: dict[str, Any]) -> list[FetchScheduleItem]:
    sources = config.get("registered_sources", {}) or {}
    schedule = []
    for source_name, source_config in sources.items():
        ttl_hours = int(source_config.get("cache_ttl_hours", 24) or 24)
        schedule.append(FetchScheduleItem(source_name, ttl_hours * 3600, bool(source_config.get("enabled", True))))
    return schedule


def run_fetch_schedule_once(config: dict[str, Any], *, dry_run: bool = False, offline_cache_only: bool = False) -> list[FetchResult]:
    return fetch_all_sources(config, dry_run=dry_run, offline_cache_only=offline_cache_only)

