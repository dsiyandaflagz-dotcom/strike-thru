from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass
class RateLimitState:
    source_name: str
    requests_per_minute: int = 10
    backoff_seconds: int = 60
    window_started_at: datetime | None = None
    requests_in_window: int = 0
    backoff_until: datetime | None = None
    warnings: list[str] | None = None

    def can_request(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        if self.backoff_until and now < self.backoff_until:
            self._warn("Source is in configured backoff.")
            return False
        if self.window_started_at is None or now - self.window_started_at >= timedelta(minutes=1):
            self.window_started_at = now
            self.requests_in_window = 0
        if self.requests_in_window >= self.requests_per_minute:
            self.backoff_until = now + timedelta(seconds=self.backoff_seconds)
            self._warn("Rate limit reached; entering backoff.")
            return False
        return True

    def record_request(self, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        if self.window_started_at is None or now - self.window_started_at >= timedelta(minutes=1):
            self.window_started_at = now
            self.requests_in_window = 0
        self.requests_in_window += 1

    def _warn(self, message: str) -> None:
        if self.warnings is None:
            self.warnings = []
        self.warnings.append(message)


def from_policy(source_name: str, policy: dict | None) -> RateLimitState:
    policy = policy or {}
    return RateLimitState(
        source_name=source_name,
        requests_per_minute=int(policy.get("requests_per_minute", 10)),
        backoff_seconds=int(policy.get("backoff_seconds", 60)),
    )

