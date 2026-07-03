from __future__ import annotations

from dataclasses import dataclass
from typing import Any


STATS_BOMB_EVENT_MAP = {
    "Pass": "pass",
    "Carry": "carry",
    "Shot": "shot",
    "Pressure": "pressure",
    "Duel": "duel",
    "Foul Committed": "foul",
    "Clearance": "clearance",
    "Block": "block",
    "Ball Recovery": "ball_recovery",
    "Substitution": "substitution",
    "Bad Behaviour": "card",
    "Goal Keeper": "goalkeeper_action",
    "Goalkeeper": "goalkeeper_action",
    "Interception": "interception",
}

WYSCOUT_EVENT_MAP = {
    "pass": "pass",
    "shot": "shot",
    "duel": "duel",
    "foul": "foul",
    "free_kick": "set_piece",
    "save_attempt": "goalkeeper_action",
    "interruption": "interception",
    "clearance": "clearance",
    "touch": "carry",
}

KAGGLE_EVENT_MAP = {
    "shoton": "shot",
    "shotoff": "shot",
    "foulcommit": "foul",
    "card": "card",
    "cross": "pass",
    "corner": "set_piece",
    "substitution": "substitution",
}

PROVIDER_EVENT_MAPS = {
    "statsbomb": STATS_BOMB_EVENT_MAP,
    "wyscout": WYSCOUT_EVENT_MAP,
    "kaggle_european_soccer": KAGGLE_EVENT_MAP,
    "future": {},
}

PROVIDER_COORDINATE_SYSTEMS = {
    "statsbomb": {"length": 120.0, "width": 80.0, "origin": "top_left"},
    "wyscout": {"length": 100.0, "width": 100.0, "origin": "top_left"},
    "kaggle_european_soccer": {"length": 100.0, "width": 100.0, "origin": "unknown"},
    "future": {"length": 120.0, "width": 80.0, "origin": "unknown"},
}


@dataclass(frozen=True)
class ProviderMappingResult:
    provider: str
    raw_event_type: str | None
    internal_event_type: str
    warning: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "raw_event_type": self.raw_event_type,
            "internal_event_type": self.internal_event_type,
            "warning": self.warning,
        }


def normalize_provider_name(provider: str) -> str:
    normalized = str(provider or "future").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "stats_bomb": "statsbomb",
        "statsbomb": "statsbomb",
        "statsbomb_open_data": "statsbomb",
        "statsbombpy": "statsbomb",
        "wyscout": "wyscout",
        "wyscout_public_event_dataset": "wyscout",
        "kaggle": "kaggle_european_soccer",
        "kaggle_european_soccer_database": "kaggle_european_soccer",
        "metrica_sample_tracking_data": "future",
    }
    return aliases.get(normalized, normalized)


def map_provider_event_type(provider: str, raw_event_type: Any) -> ProviderMappingResult:
    provider_key = normalize_provider_name(provider)
    raw = None if raw_event_type is None else str(raw_event_type)
    mapping = PROVIDER_EVENT_MAPS.get(provider_key, {})
    internal = mapping.get(raw, mapping.get(str(raw).strip().lower() if raw is not None else ""))
    if internal:
        return ProviderMappingResult(provider_key, raw, internal, "")
    return ProviderMappingResult(
        provider_key,
        raw,
        "set_piece" if raw and "corner" in raw.lower() else "duel",
        "Unknown provider event type mapped to conservative generic type; do not infer advanced value.",
    )


def coordinate_system_for_provider(provider: str) -> dict[str, float | str]:
    return PROVIDER_COORDINATE_SYSTEMS.get(normalize_provider_name(provider), PROVIDER_COORDINATE_SYSTEMS["future"])
