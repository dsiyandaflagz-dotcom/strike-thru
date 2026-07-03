from src.data.feature_provenance import passing_feature_provenance, provenance_for_feature


def test_passing_features_record_raw_source_origin() -> None:
    records = {record.feature_name: record for record in passing_feature_provenance()}
    assert records["raw_pass_event"].source_id in {"statsbomb_open_data", "wyscout_public_event_dataset"}
    assert records["pass_length"].is_derived is True
    assert records["chemistry_from_pass_network"].disabled_if_missing is True


def test_line_breaking_pass_is_low_confidence_without_positional_data() -> None:
    record = provenance_for_feature("line_breaking_pass")
    assert record.coverage_required == "positional_or_tracking_data"
    assert "proxy" in record.fallback_behavior

