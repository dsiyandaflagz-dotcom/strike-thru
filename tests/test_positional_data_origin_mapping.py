from src.data.feature_provenance import positional_feature_provenance, provenance_for_feature


def test_positional_features_require_tracking_or_360_sources() -> None:
    record = provenance_for_feature("player_x")
    assert record.coverage_required == "tracking_or_360_data"
    assert record.disabled_if_missing is True
    assert any(item.feature_name == "pitch_control_proxy" for item in positional_feature_provenance())

