from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re
import unicodedata

try:
    from rapidfuzz import fuzz
    _HAS_RAPIDFUZZ = True
except ImportError:  # pragma: no cover
    _HAS_RAPIDFUZZ = False


FUZZY_MATCH_THRESHOLD = 94.0

CONFIDENCE_EXACT_NAME = "exact_name"
CONFIDENCE_HIGH = "high_confidence"
CONFIDENCE_MEDIUM = "medium_confidence"
CONFIDENCE_AMBIGUOUS = "ambiguous"
CONFIDENCE_UNMATCHED = "unmatched"


@dataclass(frozen=True)
class ManagerRecord:
    manager_id: str
    display_name: str
    known_aliases: tuple[str, ...] = tuple()
    team: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    source: str = "manual"


@dataclass(frozen=True)
class ManagerMappingResult:
    matched: bool
    confidence_level: str
    manager_id: str | None
    display_name: str
    method: str
    confidence_score: float
    uncertain: bool
    warning: str


@dataclass(frozen=True)
class ManagerTeamLink:
    manager_id: str | None
    display_name: str
    team: str
    start_date: str | None
    end_date: str | None
    source: str
    uncertain: bool
    warning: str


def normalize_manager_name(name: str) -> str:
    if not isinstance(name, str):
        return ""
    cleaned = re.sub(r"[._]+", " ", name.strip())
    return re.sub(r"\s+", " ", cleaned)


def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def make_manager_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", strip_accents(normalize_manager_name(name)).lower())


def _names_for_record(record: ManagerRecord) -> list[str]:
    return [record.display_name, *record.known_aliases]


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(str(value)[:10])


def _date_in_known_range(match_date: str | None, record: ManagerRecord) -> bool:
    parsed_match_date = _parse_date(match_date)
    if parsed_match_date is None:
        return True
    start = _parse_date(record.start_date)
    end = _parse_date(record.end_date)
    if start and parsed_match_date < start:
        return False
    if end and parsed_match_date > end:
        return False
    return True


class ManagerMapper:
    """Conservative manager/coach mapper.

    Manager links use names, team context, and date ranges present in the data.
    They must not use future career outcomes to identify earlier matches.
    """

    def __init__(self, managers: list[ManagerRecord] | None = None, fuzzy_threshold: float = FUZZY_MATCH_THRESHOLD) -> None:
        self.managers = managers or []
        self.fuzzy_threshold = fuzzy_threshold
        self.audit_trail: list[ManagerMappingResult] = []

    def resolve(
        self,
        name: str,
        team: str | None = None,
        match_date: str | None = None,
    ) -> ManagerMappingResult:
        normalized = normalize_manager_name(name)
        if not normalized:
            result = ManagerMappingResult(False, CONFIDENCE_UNMATCHED, None, "", "empty", 0.0, True, "Missing manager name.")
            self.audit_trail.append(result)
            return result

        key = make_manager_key(normalized)
        exact = [
            record
            for record in self.managers
            if any(make_manager_key(candidate) == key for candidate in _names_for_record(record))
        ]
        if team:
            exact_context = [
                record
                for record in exact
                if (record.team or "").lower() == team.lower() and _date_in_known_range(match_date, record)
            ]
            if len(exact_context) == 1:
                record = exact_context[0]
                result = ManagerMappingResult(True, CONFIDENCE_EXACT_NAME, record.manager_id, record.display_name, "exact_name_team_date", 1.0, False, "")
                self.audit_trail.append(result)
                return result
            if len(exact_context) > 1:
                result = ManagerMappingResult(False, CONFIDENCE_AMBIGUOUS, None, normalized, "exact_name_team_date", 1.0, True, "Multiple manager records match name, team, and date.")
                self.audit_trail.append(result)
                return result

        if len(exact) == 1 and _date_in_known_range(match_date, exact[0]):
            record = exact[0]
            uncertain = team is not None and record.team is not None and record.team.lower() != team.lower()
            warning = "Manager team context differs from record." if uncertain else ""
            result = ManagerMappingResult(True, CONFIDENCE_EXACT_NAME, record.manager_id, record.display_name, "exact_name", 1.0, uncertain, warning)
            self.audit_trail.append(result)
            return result
        if len(exact) > 1:
            result = ManagerMappingResult(False, CONFIDENCE_AMBIGUOUS, None, normalized, "exact_name", 1.0, True, "Name matched multiple managers; not merged silently.")
            self.audit_trail.append(result)
            return result

        if _HAS_RAPIDFUZZ:
            scored: list[tuple[float, ManagerRecord]] = []
            for record in self.managers:
                if not _date_in_known_range(match_date, record):
                    continue
                best = max(fuzz.ratio(make_manager_key(normalized), make_manager_key(candidate)) for candidate in _names_for_record(record))
                scored.append((float(best), record))
            scored.sort(key=lambda item: item[0], reverse=True)
            if scored and scored[0][0] >= self.fuzzy_threshold:
                if len(scored) > 1 and scored[1][0] >= self.fuzzy_threshold:
                    result = ManagerMappingResult(False, CONFIDENCE_AMBIGUOUS, None, normalized, "fuzzy", scored[0][0], True, "Multiple high-confidence fuzzy manager matches.")
                    self.audit_trail.append(result)
                    return result
                record = scored[0][1]
                result = ManagerMappingResult(True, CONFIDENCE_HIGH, record.manager_id, record.display_name, "fuzzy_high_confidence", scored[0][0], False, "")
                self.audit_trail.append(result)
                return result

        result = ManagerMappingResult(False, CONFIDENCE_UNMATCHED, None, normalized, "unmatched", 0.0, True, "No high-confidence manager match.")
        self.audit_trail.append(result)
        return result

    def link_to_team(
        self,
        manager_name: str,
        team: str,
        start_date: str | None = None,
        end_date: str | None = None,
        source: str = "manual",
    ) -> ManagerTeamLink:
        resolved = self.resolve(manager_name, team=team, match_date=start_date)
        uncertain = resolved.uncertain or not resolved.matched or not start_date
        warning = resolved.warning
        if not start_date:
            warning = "Missing start date; manager-team link is uncertain."
        return ManagerTeamLink(
            manager_id=resolved.manager_id,
            display_name=resolved.display_name or normalize_manager_name(manager_name),
            team=team,
            start_date=start_date,
            end_date=end_date,
            source=source,
            uncertain=uncertain,
            warning=warning,
        )

    def get_audit_trail(self) -> list[ManagerMappingResult]:
        return list(self.audit_trail)

