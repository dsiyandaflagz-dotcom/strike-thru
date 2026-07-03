from __future__ import annotations

from dataclasses import dataclass
from typing import Any


INTERNAL_EVENT_TYPES = {
    "pass",
    "carry",
    "shot",
    "pressure",
    "tackle",
    "interception",
    "duel",
    "foul",
    "clearance",
    "block",
    "ball_recovery",
    "substitution",
    "card",
    "goalkeeper_action",
    "set_piece",
}

OUTCOME_ALIASES = {
    "complete": "successful",
    "successful": "successful",
    "success": "successful",
    "won": "successful",
    "goal": "successful",
    "incomplete": "unsuccessful",
    "unsuccessful": "unsuccessful",
    "failed": "unsuccessful",
    "lost": "unsuccessful",
    "off target": "unsuccessful",
    "saved": "unsuccessful",
    "blocked": "blocked",
    "unknown": "unknown",
    "": "unknown",
    None: "unknown",
}

SEMANTICALLY_PROVIDER_SPECIFIC = {
    "pressure",
    "duel",
    "goalkeeper_action",
    "set_piece",
}


@dataclass(frozen=True)
class EventSemanticWarning:
    code: str
    message: str
    provider: str
    raw_event_type: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "provider": self.provider,
            "raw_event_type": self.raw_event_type,
        }


def normalize_outcome(value: Any) -> str:
    key = value if value is None else str(value).strip().lower().replace("_", " ")
    return OUTCOME_ALIASES.get(key, str(key).replace(" ", "_") if key else "unknown")


def validate_internal_event_type(event_type: str) -> str:
    if event_type not in INTERNAL_EVENT_TYPES:
        raise ValueError(f"Unsupported internal event type: {event_type}")
    return event_type


def semantic_warnings(provider: str, internal_event_type: str, raw_event_type: str | None = None) -> list[EventSemanticWarning]:
    warnings: list[EventSemanticWarning] = []
    if internal_event_type in SEMANTICALLY_PROVIDER_SPECIFIC:
        warnings.append(EventSemanticWarning(
            code="provider_definition_not_directly_comparable",
            message=f"{internal_event_type} definitions can vary by provider; compare with caution.",
            provider=provider,
            raw_event_type=raw_event_type,
        ))
    return warnings
