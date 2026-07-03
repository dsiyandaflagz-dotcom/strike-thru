from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata

try:
    from rapidfuzz import fuzz
    _HAS_RAPIDFUZZ = True
except ImportError:  # pragma: no cover
    _HAS_RAPIDFUZZ = False


FUZZY_MATCH_THRESHOLD = 92.0

COMMON_TEAM_ALIASES = {
    "manutd": "Manchester United",
    "manunited": "Manchester United",
    "manchesterutd": "Manchester United",
    "manu": "Manchester United",
    "intermilan": "Internazionale",
    "internazionale": "Internazionale",
    "bayernmunchen": "Bayern Munich",
    "fcbayernmunich": "Bayern Munich",
    "psg": "Paris Saint-Germain",
    "parisstgermain": "Paris Saint-Germain",
    "spurs": "Tottenham Hotspur",
}


@dataclass(frozen=True)
class MappingAuditRecord:
    raw_name: str
    normalized_name: str
    mapped_name: str
    method: str
    confidence: float
    warning: str


def normalize_team_name(name: str) -> str:
    """Strip whitespace and collapse repeated spaces while preserving display case."""
    if not isinstance(name, str):
        return ""
    cleaned = re.sub(r"[._]+", " ", name.strip())
    return re.sub(r"\s+", " ", cleaned)


def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def make_team_key(name: str) -> str:
    """Create a case-insensitive matching key for a team name."""
    normalized = strip_accents(normalize_team_name(name)).lower()
    return re.sub(r"[^a-z0-9]+", "", normalized)


def map_team_name_with_audit(
    name: str,
    known_teams: list[str] | None = None,
    threshold: float = FUZZY_MATCH_THRESHOLD,
) -> tuple[str, MappingAuditRecord]:
    """Map a team name only on exact or high-confidence fuzzy matches."""
    normalized = normalize_team_name(name)
    if not normalized:
        audit = MappingAuditRecord(str(name), "", "", "empty", 0.0, "Empty or non-string team name.")
        return "", audit
    if not known_teams:
        audit = MappingAuditRecord(normalized, normalized, normalized, "new_team", 1.0, "")
        return normalized, audit

    incoming_key = make_team_key(normalized)
    for team in known_teams:
        candidate = normalize_team_name(team)
        if incoming_key == make_team_key(candidate):
            audit = MappingAuditRecord(normalized, normalized, candidate, "exact_key", 1.0, "")
            return candidate, audit

    alias_target = COMMON_TEAM_ALIASES.get(incoming_key)
    if alias_target:
        for team in known_teams:
            candidate = normalize_team_name(team)
            if make_team_key(alias_target) == make_team_key(candidate):
                audit = MappingAuditRecord(normalized, normalized, candidate, "common_alias", 1.0, "")
                return candidate, audit
        audit = MappingAuditRecord(normalized, normalized, alias_target, "common_alias_new_team", 0.95, "")
        return alias_target, audit

    if not _HAS_RAPIDFUZZ:
        audit = MappingAuditRecord(
            normalized,
            normalized,
            normalized,
            "unmatched",
            0.0,
            "Fuzzy matching unavailable; preserving original display name.",
        )
        return normalized, audit

    best_match: str | None = None
    best_score = 0.0
    for team in known_teams:
        score = float(fuzz.ratio(incoming_key, make_team_key(team)))
        if score > best_score:
            best_score = score
            best_match = normalize_team_name(team)

    if best_match and best_score >= threshold:
        audit = MappingAuditRecord(normalized, normalized, best_match, "fuzzy_high_confidence", best_score, "")
        return best_match, audit

    audit = MappingAuditRecord(
        normalized,
        normalized,
        normalized,
        "unmatched_low_confidence",
        best_score,
        "Low-confidence match not merged silently.",
    )
    return normalized, audit


def map_team_name(name: str, known_teams: list[str] | None = None) -> str:
    """Map a team name to a known display name only when confidence is high."""
    mapped, _ = map_team_name_with_audit(name, known_teams)
    return mapped


class TeamMapper:
    """Normalize and cautiously map team display names with an audit trail."""

    def __init__(self) -> None:
        self.audit_trail: list[MappingAuditRecord] = []

    def normalize(self, team_name: str) -> str:
        return normalize_team_name(team_name)

    def _make_key(self, value: str) -> str:
        return make_team_key(value)

    def fuzzy_match(self, team_name: str, candidates: list[str]) -> str | None:
        mapped, audit = map_team_name_with_audit(team_name, candidates)
        self.audit_trail.append(audit)
        return mapped if mapped != normalize_team_name(team_name) else None

    def map(self, team_name: str, known_teams: list[str] | None = None) -> str:
        mapped, audit = map_team_name_with_audit(team_name, known_teams)
        self.audit_trail.append(audit)
        return mapped

    def get_display_name(self, team_name: str) -> str:
        return self.normalize(team_name)

    def get_audit_trail(self) -> list[MappingAuditRecord]:
        return list(self.audit_trail)
