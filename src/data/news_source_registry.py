from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .source_registry import BLOCKED_SOURCE_TOKENS


SOURCE_TIERS = {
    "tier_0_official": "club, league, federation, or competition source",
    "tier_1_structured_public": "Wikidata, public transfer datasets, official reports",
    "tier_2_news_discovery": "GDELT, Guardian/Open news, RSS/news search",
    "tier_3_manual_csv": "user-provided verified data",
    "tier_4_missing_or_unknown": "no reliable context source available",
}


TEAM_PRIORITY_LEVELS = {
    "priority_1_upcoming_match",
    "priority_2_high_data_league",
    "priority_3_model_underperforming_context",
    "priority_4_high_uncertainty_team",
    "priority_5_historical_or_low_data_team",
}


@dataclass(frozen=True)
class NewsSourceRecord:
    source_name: str
    source_tier: str
    adapter_name: str
    requires_api_key: bool = False
    is_blocked: bool = False
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


NEWS_SOURCES = {
    "official_club_sources": NewsSourceRecord("official_club_sources", "tier_0_official", "official_club_sources", notes="High confidence when available."),
    "gdelt": NewsSourceRecord("gdelt", "tier_2_news_discovery", "gdelt", notes="Noisy discovery source; evidence parsing required."),
    "guardian_open_platform": NewsSourceRecord("guardian_open_platform", "tier_2_news_discovery", "guardian_open_platform", requires_api_key=True),
    "manual_csv": NewsSourceRecord("manual_csv", "tier_3_manual_csv", "manual_csv"),
}


def validate_news_source(source_name: str) -> NewsSourceRecord:
    normalized = str(source_name).lower()
    if any(token in normalized for token in BLOCKED_SOURCE_TOKENS):
        raise ValueError("Blocked news/context source: betting, odds, bookmaker, and wagering sources are forbidden.")
    return NEWS_SOURCES.get(source_name, NewsSourceRecord(source_name, "tier_4_missing_or_unknown", source_name, notes="Unverified source."))

