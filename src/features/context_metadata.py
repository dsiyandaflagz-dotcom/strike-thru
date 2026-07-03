from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class MatchContextMetadata:
    continent: str = "unknown"
    confederation: str = "unknown"
    country: str = "unknown"
    league: str = "unknown"
    competition: str = "unknown"
    competition_type: str = "unknown"
    domestic_or_international: str = "unknown"
    club_or_national_team: str = "unknown"
    season: str = "unknown"
    data_coverage_level: str = "unknown"
    match_type: str = "unknown"
    neutral_venue: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def context_from_row(row: dict[str, Any]) -> MatchContextMetadata:
    return MatchContextMetadata(
        continent=str(row.get("continent", "unknown") or "unknown"),
        confederation=str(row.get("confederation", "unknown") or "unknown"),
        country=str(row.get("country", "unknown") or "unknown"),
        league=str(row.get("league", row.get("competition", "unknown")) or "unknown"),
        competition=str(row.get("competition", "unknown") or "unknown"),
        competition_type=str(row.get("competition_type", row.get("match_type", "unknown")) or "unknown"),
        domestic_or_international=str(row.get("domestic_or_international", "unknown") or "unknown"),
        club_or_national_team=str(row.get("club_or_national_team", "unknown") or "unknown"),
        season=str(row.get("season", row.get("year", "unknown")) or "unknown"),
        data_coverage_level=str(row.get("data_coverage_level", "unknown") or "unknown"),
        match_type=str(row.get("match_type", row.get("stage", "unknown")) or "unknown"),
        neutral_venue=bool(row.get("neutral_venue", row.get("neutral", False))),
    )

