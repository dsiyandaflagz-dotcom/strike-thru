from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Top5Competition:
    competition_key: str
    display_name: str
    country: str
    continent: str = "Europe"
    confederation: str = "UEFA"
    competition_type: str = "domestic_league"
    enabled: bool = True


class Top5LeagueConfig:
    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.tracking = config.get("tracking", {}) or {}

    def load_top5_competitions(self, config: dict[str, Any] | None = None) -> list[Top5Competition]:
        tracking = (config or self.config).get("tracking", {}) or {}
        rows = tracking.get("top_5_major_leagues", []) or []
        return [Top5Competition(**row) for row in rows]

    def get_enabled_competitions(self) -> list[Top5Competition]:
        return [competition for competition in self.load_top5_competitions() if competition.enabled]

    def resolve_provider_competition_ids(self, source_name: str) -> dict[str, str]:
        mappings = ((self.config.get("data_sources", {}) or {}).get("registered_sources", {}) or {}).get(source_name, {}).get("top5_competition_mappings", {})
        return dict(mappings or {})

    def validate_top5_config(self) -> dict[str, Any]:
        competitions = self.get_enabled_competitions()
        keys = {competition.competition_key for competition in competitions}
        required_count = 5
        return {
            "valid": len(competitions) == required_count and len(keys) == required_count,
            "enabled_count": len(competitions),
            "competition_keys": sorted(keys),
            "warnings": [] if len(competitions) == required_count else ["Top-five league config is incomplete."],
        }


def load_top5_competitions(config: dict[str, Any]) -> list[Top5Competition]:
    return Top5LeagueConfig(config).get_enabled_competitions()

