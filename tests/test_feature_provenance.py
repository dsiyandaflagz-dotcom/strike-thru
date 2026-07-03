from src.data.feature_provenance import FEATURE_GROUPS, base_feature_provenance_catalog, missing_data_policy, provenance_for_feature


def test_every_feature_group_has_declared_source() -> None:
    groups = {record.feature_group for record in base_feature_provenance_catalog()}
    assert set(FEATURE_GROUPS).issubset(groups)


def test_every_feature_has_provenance_metadata() -> None:
    record = provenance_for_feature("pass_length")
    assert record.source_id
    assert record.as_of_date_rule
    assert record.disabled_if_missing is True


def test_missing_data_disables_feature_instead_of_inventing() -> None:
    policy = missing_data_policy("player_x")
    assert policy["disabled"] is True
    assert "requires" in policy["warning"]

