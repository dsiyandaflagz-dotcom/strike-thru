from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .provider_mappings import coordinate_system_for_provider


INTERNAL_PITCH_LENGTH = 120.0
INTERNAL_PITCH_WIDTH = 80.0


@dataclass(frozen=True)
class CoordinateNormalizationResult:
    x: float | None
    y: float | None
    original_x: float | None
    original_y: float | None
    provider_pitch_length: float
    provider_pitch_width: float
    warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_coordinates(
    x: Any,
    y: Any,
    *,
    provider: str,
    provider_pitch_length: float | None = None,
    provider_pitch_width: float | None = None,
    clamp: bool = True,
) -> CoordinateNormalizationResult:
    system = coordinate_system_for_provider(provider)
    source_length = float(provider_pitch_length or system["length"])
    source_width = float(provider_pitch_width or system["width"])
    original_x = _to_float_or_none(x)
    original_y = _to_float_or_none(y)
    warnings: list[str] = []

    if original_x is None or original_y is None:
        return CoordinateNormalizationResult(
            None,
            None,
            original_x,
            original_y,
            source_length,
            source_width,
            ["missing_or_non_numeric_coordinates"],
        )

    if source_length <= 0 or source_width <= 0:
        return CoordinateNormalizationResult(
            None,
            None,
            original_x,
            original_y,
            source_length,
            source_width,
            ["invalid_provider_pitch_dimensions"],
        )

    normalized_x = original_x / source_length * INTERNAL_PITCH_LENGTH
    normalized_y = original_y / source_width * INTERNAL_PITCH_WIDTH
    if original_x < 0 or original_x > source_length or original_y < 0 or original_y > source_width:
        warnings.append("original_coordinates_outside_provider_pitch")
        if clamp:
            normalized_x = min(max(normalized_x, 0.0), INTERNAL_PITCH_LENGTH)
            normalized_y = min(max(normalized_y, 0.0), INTERNAL_PITCH_WIDTH)

    if normalized_x < 0 or normalized_x > INTERNAL_PITCH_LENGTH or normalized_y < 0 or normalized_y > INTERNAL_PITCH_WIDTH:
        warnings.append("normalized_coordinates_outside_internal_pitch")

    return CoordinateNormalizationResult(
        x=round(float(normalized_x), 6),
        y=round(float(normalized_y), 6),
        original_x=original_x,
        original_y=original_y,
        provider_pitch_length=source_length,
        provider_pitch_width=source_width,
        warnings=warnings,
    )


def extract_xy(event: Mapping[str, Any], provider: str) -> tuple[Any, Any]:
    if "location" in event and isinstance(event["location"], (list, tuple)) and len(event["location"]) >= 2:
        return event["location"][0], event["location"][1]
    if provider == "statsbomb" and "start_location" in event and isinstance(event["start_location"], (list, tuple)):
        return event["start_location"][0], event["start_location"][1]
    return (
        event.get("x", event.get("start_x", event.get("pos_x"))),
        event.get("y", event.get("start_y", event.get("pos_y"))),
    )


def _to_float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
