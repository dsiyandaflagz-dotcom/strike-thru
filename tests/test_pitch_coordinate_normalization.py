from src.events.pitch_coordinates import (
    INTERNAL_PITCH_LENGTH,
    INTERNAL_PITCH_WIDTH,
    normalize_coordinates,
)


def test_statsbomb_coordinates_already_match_internal_pitch() -> None:
    result = normalize_coordinates(60, 40, provider="statsbomb")

    assert result.x == 60
    assert result.y == 40
    assert result.original_x == 60
    assert result.original_y == 40
    assert result.warnings == []


def test_wyscout_coordinates_scale_from_100_by_100() -> None:
    result = normalize_coordinates(50, 50, provider="wyscout")

    assert result.x == INTERNAL_PITCH_LENGTH / 2
    assert result.y == INTERNAL_PITCH_WIDTH / 2
    assert result.original_x == 50
    assert result.original_y == 50


def test_out_of_range_coordinates_are_warned_and_clamped() -> None:
    result = normalize_coordinates(125, -5, provider="statsbomb")

    assert result.x == INTERNAL_PITCH_LENGTH
    assert result.y == 0
    assert "original_coordinates_outside_provider_pitch" in result.warnings


def test_missing_coordinates_do_not_crash() -> None:
    result = normalize_coordinates(None, "bad", provider="future")

    assert result.x is None
    assert result.y is None
    assert "missing_or_non_numeric_coordinates" in result.warnings
