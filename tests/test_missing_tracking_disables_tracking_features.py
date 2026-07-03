from src.data.feature_provenance import missing_data_policy


def test_missing_tracking_disables_tracking_features() -> None:
    policy = missing_data_policy("tracking_velocity")
    assert policy["disabled"] is True
    assert "tracking_or_360_data" in policy["warning"]

