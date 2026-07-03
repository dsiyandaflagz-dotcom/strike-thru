from __future__ import annotations

from datetime import datetime


def decay_weight(published_at: str, as_of_date: str, half_life_days: float = 14.0) -> float:
    age_days = max(0, (datetime.fromisoformat(as_of_date).date() - datetime.fromisoformat(published_at).date()).days)
    return float(0.5 ** (age_days / half_life_days))

