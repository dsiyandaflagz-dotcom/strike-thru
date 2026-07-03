from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from typing import Any, Mapping

import pandas as pd

from src.entity_resolution.team_mapper import map_team_name

from .event_taxonomy import normalize_outcome, semantic_warnings, validate_internal_event_type
from .pitch_coordinates import extract_xy, normalize_coordinates
from .provider_mappings import map_provider_event_type, normalize_provider_name


@dataclass(frozen=True)
class HarmonizedEvent:
    provider: str
    provider_event_id: str | None
    provider_match_id: str | None
    raw_event_type: str | None
    event_type: str
    outcome: str
    team_id: str | None
    player_id: str | None
    team_name: str | None
    player_name: str | None
    minute: float | None
    second: float | None
    x: float | None
    y: float | None
    original_x: float | None
    original_y: float | None
    raw_event: dict[str, Any]
    raw_provider_fields: dict[str, Any]
    semantic_warnings: list[dict[str, Any]] = field(default_factory=list)
    comparable_provider_definition: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def harmonize_event(
    event: Mapping[str, Any],
    *,
    provider: str,
    known_teams: list[str] | None = None,
    player_mapper: Any | None = None,
) -> HarmonizedEvent:
    provider_key = normalize_provider_name(provider)
    raw_payload = dict(event)
    raw_event_type = _raw_event_type(raw_payload, provider_key)
    mapping = map_provider_event_type(provider_key, raw_event_type)
    event_type = validate_internal_event_type(mapping.internal_event_type)
    x_raw, y_raw = extract_xy(raw_payload, provider_key)
    coordinates = normalize_coordinates(x_raw, y_raw, provider=provider_key)
    warnings = [warning.to_dict() for warning in semantic_warnings(provider_key, event_type, raw_event_type)]
    if mapping.warning:
        warnings.append({
            "code": "unknown_provider_event_type",
            "message": mapping.warning,
            "provider": provider_key,
            "raw_event_type": raw_event_type,
        })
    warnings.extend({"code": warning, "message": warning, "provider": provider_key, "raw_event_type": raw_event_type} for warning in coordinates.warnings)

    team_name = _team_name(raw_payload)
    normalized_team = map_team_name(team_name, known_teams) if team_name else None
    player_name = _player_name(raw_payload)
    player_result = None
    if player_mapper is not None and player_name:
        player_result = player_mapper.resolve(
            player_name,
            provider_ids={provider_key: str(_player_id(raw_payload))} if _player_id(raw_payload) is not None else None,
            team=normalized_team,
        )
        if getattr(player_result, "ambiguous", False) or not getattr(player_result, "matched", False):
            warnings.append({
                "code": "player_mapping_not_high_confidence",
                "message": getattr(player_result, "warning", "Player mapping unavailable."),
                "provider": provider_key,
                "raw_event_type": raw_event_type,
            })

    comparable = not any(item["code"] == "provider_definition_not_directly_comparable" for item in warnings)
    return HarmonizedEvent(
        provider=provider_key,
        provider_event_id=_string_or_none(raw_payload.get("id", raw_payload.get("eventId", raw_payload.get("event_id")))),
        provider_match_id=_string_or_none(raw_payload.get("match_id", raw_payload.get("matchId", raw_payload.get("game_id")))),
        raw_event_type=raw_event_type,
        event_type=event_type,
        outcome=normalize_outcome(_outcome(raw_payload, provider_key)),
        team_id=_string_or_none(_team_id(raw_payload)),
        player_id=_string_or_none(
            getattr(player_result, "canonical_player_id", None)
            if player_result is not None and getattr(player_result, "canonical_player_id", None)
            else _player_id(raw_payload)
        ),
        team_name=normalized_team,
        player_name=getattr(player_result, "display_name", None) if player_result is not None and getattr(player_result, "display_name", None) else player_name,
        minute=_float_or_none(raw_payload.get("minute")),
        second=_float_or_none(raw_payload.get("second")),
        x=coordinates.x,
        y=coordinates.y,
        original_x=coordinates.original_x,
        original_y=coordinates.original_y,
        raw_event=raw_payload,
        raw_provider_fields=raw_payload,
        semantic_warnings=warnings,
        comparable_provider_definition=comparable,
    )


def harmonize_events(
    events: list[Mapping[str, Any]] | pd.DataFrame,
    *,
    provider: str,
    known_teams: list[str] | None = None,
    player_mapper: Any | None = None,
) -> pd.DataFrame:
    rows = events.to_dict(orient="records") if isinstance(events, pd.DataFrame) else list(events)
    harmonized = [
        harmonize_event(row, provider=provider, known_teams=known_teams, player_mapper=player_mapper).to_dict()
        for row in rows
    ]
    frame = pd.DataFrame(harmonized)
    if not frame.empty:
        frame["raw_event_json"] = frame["raw_event"].apply(lambda value: json.dumps(value, sort_keys=True, default=str))
    return frame


def _raw_event_type(event: Mapping[str, Any], provider: str) -> str | None:
    if provider == "statsbomb":
        value = event.get("type")
        if isinstance(value, Mapping):
            return _string_or_none(value.get("name"))
        return _string_or_none(value)
    return _string_or_none(event.get("eventName", event.get("event_type", event.get("type", event.get("subEventName")))))


def _outcome(event: Mapping[str, Any], provider: str) -> Any:
    if "outcome" in event:
        value = event["outcome"]
        if isinstance(value, Mapping):
            return value.get("name")
        return value
    if provider == "statsbomb":
        for key in ("pass", "shot", "duel", "interception"):
            detail = event.get(key)
            if isinstance(detail, Mapping) and "outcome" in detail:
                outcome = detail["outcome"]
                return outcome.get("name") if isinstance(outcome, Mapping) else outcome
    return event.get("result", event.get("tags", "unknown"))


def _team_name(event: Mapping[str, Any]) -> str | None:
    value = event.get("team")
    if isinstance(value, Mapping):
        return _string_or_none(value.get("name"))
    return _string_or_none(event.get("team_name", value))


def _player_name(event: Mapping[str, Any]) -> str | None:
    value = event.get("player")
    if isinstance(value, Mapping):
        return _string_or_none(value.get("name"))
    return _string_or_none(event.get("player_name", value))


def _team_id(event: Mapping[str, Any]) -> Any:
    value = event.get("team")
    if isinstance(value, Mapping):
        return value.get("id")
    return event.get("team_id", event.get("teamId"))


def _player_id(event: Mapping[str, Any]) -> Any:
    value = event.get("player")
    if isinstance(value, Mapping):
        return value.get("id")
    return event.get("player_id", event.get("playerId"))


def _string_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text if text else None


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
