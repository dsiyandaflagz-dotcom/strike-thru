from src.data.feature_provenance import event_derived_position_policy


def test_event_derived_average_positions_are_low_confidence() -> None:
    policy = event_derived_position_policy()
    assert policy["confidence_label"] == "low"
    assert "lower confidence" in policy["warning"]

