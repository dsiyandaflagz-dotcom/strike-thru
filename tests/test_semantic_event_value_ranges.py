import pytest

from src.events.event_taxonomy import INTERNAL_EVENT_TYPES, normalize_outcome, semantic_warnings, validate_internal_event_type
from src.events.provider_harmonizer import harmonize_event
from src.events.provider_mappings import map_provider_event_type


def test_internal_event_types_are_limited_to_expected_taxonomy() -> None:
    expected = {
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

    assert INTERNAL_EVENT_TYPES == expected
    assert validate_internal_event_type("pass") == "pass"
    with pytest.raises(ValueError, match="Unsupported internal event type"):
        validate_internal_event_type("expected_threat")


def test_outcomes_normalize_to_safe_labels() -> None:
    assert normalize_outcome("Complete") == "successful"
    assert normalize_outcome("lost") == "unsuccessful"
    assert normalize_outcome(None) == "unknown"


def test_semantic_warnings_for_provider_specific_definitions() -> None:
    warnings = semantic_warnings("statsbomb", "pressure", "Pressure")

    assert warnings
    assert warnings[0].code == "provider_definition_not_directly_comparable"


def test_unknown_provider_event_type_warns_and_does_not_fake_value() -> None:
    event = harmonize_event(
        {
            "eventId": "w1",
            "eventName": "very_specific_provider_metric",
            "x": 50,
            "y": 50,
        },
        provider="wyscout",
    )

    assert event.event_type in INTERNAL_EVENT_TYPES
    assert event.raw_event_type == "very_specific_provider_metric"
    assert any(warning["code"] == "unknown_provider_event_type" for warning in event.semantic_warnings)
    assert "xg" not in event.to_dict()
    assert "expected_threat" not in event.to_dict()


def test_provider_mapping_keeps_raw_type_and_warning() -> None:
    result = map_provider_event_type("kaggle", "corner")

    assert result.provider == "kaggle_european_soccer"
    assert result.raw_event_type == "corner"
    assert result.internal_event_type == "set_piece"
