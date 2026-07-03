from src.data.source_coverage_audit import audit_configured_sources, feature_availability_for_match, make_coverage_record


def test_source_coverage_audit_uses_required_statuses() -> None:
    record = make_coverage_record("statsbomb_open_data", "events", partial=True)
    assert record.coverage_status == "partial"
    assert record.usable_for_training is True
    blocked = make_coverage_record("blocked_betting_source", "odds", blocked=True)
    assert blocked.coverage_status == "blocked"
    assert blocked.usable_for_prediction is False


def test_audit_configured_sources_returns_rows() -> None:
    records = audit_configured_sources()
    assert records
    assert any(record.source_id == "statsbomb_open_data" for record in records)


def test_feature_availability_by_match_disables_missing_data() -> None:
    row = feature_availability_for_match(1, "tracking", "missing")
    assert row["disabled"] is True
    assert "disabled" in row["warning"]

