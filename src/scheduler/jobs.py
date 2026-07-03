from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ScheduledJob:
    name: str
    interval_seconds: int
    handler: Callable[[], object]
    enabled: bool = True

