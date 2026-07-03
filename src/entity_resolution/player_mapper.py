from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any

import yaml

try:
    from rapidfuzz import fuzz
    _HAS_RAPIDFUZZ = True
except ImportError:  # pragma: no cover
    _HAS_RAPIDFUZZ = False


FUZZY_MATCH_THRESHOLD = 94.0

CONFIDENCE_EXACT_PROVIDER_ID = "exact_provider_id"
CONFIDENCE_EXACT_NAME = "exact_name"
CONFIDENCE_HIGH = "high_confidence"
CONFIDENCE_MEDIUM = "medium_confidence"
CONFIDENCE_AMBIGUOUS = "ambiguous"
CONFIDENCE_UNMATCHED = "unmatched"


@dataclass(frozen=True)
class CanonicalPlayerRecord:
    canonical_player_id: str
    display_name: str
    known_aliases: list[str] = field(default_factory=list)
    provider_ids: dict[str, str | None] = field(default_factory=lambda: {
        "statsbomb": None,
        "wyscout": None,
        "local": None,
        "news": None,
    })
    date_of_birth: str | None = None
    nationality: str | None = None
    primary_position: str | None = None
    current_team: str | None = None
    confidence_notes: str = ""


@dataclass(frozen=True)
class PlayerMatchResult:
    matched: bool
    confidence_level: str
    canonical_player_id: str | None
    display_name: str | None
    method: str
    confidence_score: float
    ambiguous: bool
    warning: str
    audit: dict[str, Any]

    @property
    def safe_for_player_elo_update(self) -> bool:
        return self.matched and not self.ambiguous and self.confidence_level in {
            CONFIDENCE_EXACT_PROVIDER_ID,
            CONFIDENCE_HIGH,
        }


def normalize_player_name(name: str) -> str:
    if not isinstance(name, str):
        return ""
    return re.sub(r"\s+", " ", name.strip())


def make_player_key(name: str) -> str:
    normalized = normalize_player_name(name).lower()
    return re.sub(r"[^a-z0-9]+", "", normalized)


def load_player_aliases(config_path: str | Path = "configs/player_aliases.yaml") -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        return {"aliases": [], "manual_overrides": []}
    with open(path, "r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    loaded.setdefault("aliases", [])
    loaded.setdefault("manual_overrides", [])
    return loaded


def _provider_match(
    provider_ids: dict[str, str] | None,
    records: list[CanonicalPlayerRecord],
) -> list[CanonicalPlayerRecord]:
    if not provider_ids:
        return []
    matches = []
    for record in records:
        for provider, incoming_id in provider_ids.items():
            if incoming_id and record.provider_ids.get(provider) == incoming_id:
                matches.append(record)
                break
    return matches


def _names_for_record(record: CanonicalPlayerRecord) -> list[str]:
    return [record.display_name, *record.known_aliases]


def _exact_name_matches(name: str, records: list[CanonicalPlayerRecord]) -> list[CanonicalPlayerRecord]:
    key = make_player_key(name)
    return [
        record
        for record in records
        if any(make_player_key(candidate) == key for candidate in _names_for_record(record))
    ]


def _context_matches(
    candidates: list[CanonicalPlayerRecord],
    team: str | None = None,
    season: str | None = None,
    nationality: str | None = None,
    position: str | None = None,
) -> list[CanonicalPlayerRecord]:
    del season  # Reserved for provider-backed history later.
    filtered = candidates
    if team:
        filtered = [record for record in filtered if (record.current_team or "").lower() == team.lower()]
    if nationality:
        filtered = [record for record in filtered if (record.nationality or "").lower() == nationality.lower()]
    if position:
        filtered = [record for record in filtered if (record.primary_position or "").lower() == position.lower()]
    return filtered


def _manual_override(
    name: str,
    aliases_config: dict[str, Any],
    team: str | None = None,
    season: str | None = None,
) -> dict[str, Any] | None:
    key = make_player_key(name)
    for override in aliases_config.get("manual_overrides", []):
        names = [override.get("alias", ""), *override.get("aliases", [])]
        if key not in {make_player_key(value) for value in names}:
            continue
        if team and override.get("team") and override["team"].lower() != team.lower():
            continue
        if season and override.get("season") and str(override["season"]) != str(season):
            continue
        return override
    return None


def _manual_alias(
    name: str,
    aliases_config: dict[str, Any],
    team: str | None = None,
    season: str | None = None,
) -> dict[str, Any] | None:
    key = make_player_key(name)
    for alias_record in aliases_config.get("aliases", []):
        names = [alias_record.get("alias", ""), *alias_record.get("aliases", [])]
        if key not in {make_player_key(value) for value in names}:
            continue
        if team and alias_record.get("team") and alias_record["team"].lower() != team.lower():
            continue
        if season and alias_record.get("season") and str(alias_record["season"]) != str(season):
            continue
        return alias_record
    return None


def _result(
    matched: bool,
    confidence_level: str,
    record: CanonicalPlayerRecord | None,
    method: str,
    confidence_score: float,
    ambiguous: bool,
    warning: str,
    audit: dict[str, Any],
) -> PlayerMatchResult:
    return PlayerMatchResult(
        matched=matched,
        confidence_level=confidence_level,
        canonical_player_id=record.canonical_player_id if record else None,
        display_name=record.display_name if record else None,
        method=method,
        confidence_score=confidence_score,
        ambiguous=ambiguous,
        warning=warning,
        audit=audit,
    )


class PlayerMapper:
    """Conservative player entity-resolution skeleton.

    This mapper prepares canonical player matching before provider-backed event
    ingestion exists. It does not claim full provider coverage.
    """

    def __init__(
        self,
        canonical_players: list[CanonicalPlayerRecord] | None = None,
        aliases_config: dict[str, Any] | None = None,
        fuzzy_threshold: float = FUZZY_MATCH_THRESHOLD,
    ) -> None:
        self.canonical_players = canonical_players or []
        self.aliases_config = aliases_config or {"aliases": [], "manual_overrides": []}
        self.fuzzy_threshold = fuzzy_threshold
        self.audit_trail: list[PlayerMatchResult] = []

    def resolve(
        self,
        name: str,
        provider_ids: dict[str, str] | None = None,
        team: str | None = None,
        season: str | None = None,
        nationality: str | None = None,
        position: str | None = None,
    ) -> PlayerMatchResult:
        normalized = normalize_player_name(name)
        audit = {
            "raw_name": name,
            "normalized_name": normalized,
            "team": team,
            "season": season,
            "nationality": nationality,
            "position": position,
        }

        override = _manual_override(normalized, self.aliases_config, team, season)
        if override:
            record = next(
                (
                    player
                    for player in self.canonical_players
                    if player.canonical_player_id == override.get("canonical_player_id")
                ),
                None,
            )
            if record:
                result = _result(True, CONFIDENCE_HIGH, record, "manual_override", 1.0, False, "", {
                    **audit,
                    "manual_override": override,
                    "auditable": True,
                })
                self.audit_trail.append(result)
                return result

        alias = _manual_alias(normalized, self.aliases_config, team, season)
        if alias:
            record = next(
                (
                    player
                    for player in self.canonical_players
                    if player.canonical_player_id == alias.get("canonical_player_id")
                ),
                None,
            )
            if record:
                result = _result(True, CONFIDENCE_HIGH, record, "manual_alias", 0.98, False, "", {
                    **audit,
                    "manual_alias": alias,
                    "auditable": True,
                })
                self.audit_trail.append(result)
                return result

        provider_matches = _provider_match(provider_ids, self.canonical_players)
        if len(provider_matches) == 1:
            result = _result(True, CONFIDENCE_EXACT_PROVIDER_ID, provider_matches[0], "exact_provider_id", 1.0, False, "", audit)
            self.audit_trail.append(result)
            return result
        if len(provider_matches) > 1:
            result = _result(False, CONFIDENCE_AMBIGUOUS, None, "exact_provider_id", 1.0, True, "Provider ID matched multiple players.", audit)
            self.audit_trail.append(result)
            return result

        exact_matches = _exact_name_matches(normalized, self.canonical_players)
        if len(exact_matches) == 1:
            result = _result(True, CONFIDENCE_HIGH, exact_matches[0], "exact_normalized_name", 1.0, False, "", audit)
            self.audit_trail.append(result)
            return result
        if len(exact_matches) > 1:
            contextual = _context_matches(exact_matches, team=team, season=season)
            if len(contextual) == 1:
                result = _result(True, CONFIDENCE_HIGH, contextual[0], "name_team_season", 0.95, False, "", audit)
                self.audit_trail.append(result)
                return result
            contextual = _context_matches(exact_matches, nationality=nationality, position=position)
            if len(contextual) == 1:
                result = _result(True, CONFIDENCE_MEDIUM, contextual[0], "name_nationality_position", 0.85, False, "", audit)
                self.audit_trail.append(result)
                return result
            result = _result(False, CONFIDENCE_AMBIGUOUS, None, "exact_normalized_name", 1.0, True, "Name matched multiple canonical players.", audit)
            self.audit_trail.append(result)
            return result

        if _HAS_RAPIDFUZZ and normalized:
            scored: list[tuple[float, CanonicalPlayerRecord]] = []
            for record in self.canonical_players:
                best = max(fuzz.ratio(make_player_key(normalized), make_player_key(candidate)) for candidate in _names_for_record(record))
                scored.append((float(best), record))
            scored.sort(key=lambda item: item[0], reverse=True)
            if scored and scored[0][0] >= self.fuzzy_threshold:
                if len(scored) > 1 and scored[1][0] >= self.fuzzy_threshold:
                    result = _result(False, CONFIDENCE_AMBIGUOUS, None, "fuzzy", scored[0][0], True, "Multiple high-confidence fuzzy player matches.", audit)
                    self.audit_trail.append(result)
                    return result
                result = _result(True, CONFIDENCE_HIGH, scored[0][1], "fuzzy_high_confidence", scored[0][0], False, "", audit)
                self.audit_trail.append(result)
                return result

        result = _result(False, CONFIDENCE_UNMATCHED, None, "unmatched", 0.0, False, "No high-confidence canonical player match.", audit)
        self.audit_trail.append(result)
        return result

    def get_audit_trail(self) -> list[PlayerMatchResult]:
        return list(self.audit_trail)
