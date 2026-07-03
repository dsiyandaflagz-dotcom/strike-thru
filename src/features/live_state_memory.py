from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class LiveStateMemory:
    """In-memory live state that refuses to store events after the current minute."""

    match_id: int
    current_minute: float = 0.0
    events: list[dict[str, Any]] = field(default_factory=list)

    def advance_to(self, minute: float) -> None:
        if minute < self.current_minute:
            raise ValueError("Live state cannot move backwards.")
        self.current_minute = float(minute)

    def add_event(self, event: dict[str, Any]) -> bool:
        minute = float(event.get("minute", 0.0) or 0.0)
        if minute > self.current_minute:
            return False
        if str(event.get("match_id")) != str(self.match_id):
            return False
        self.events.append(dict(event))
        return True

    def snapshot(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["events"] = [event for event in self.events if float(event.get("minute", 0.0) or 0.0) <= self.current_minute]
        return payload

