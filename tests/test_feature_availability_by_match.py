from src.data.source_coverage_audit import feature_availability_for_match


def test_feature_availability_by_match_records_warning() -> None:
    row = feature_availability_for_match(7, "news_context", "partial")
    assert row["match_id"] == 7
    assert row["coverage_status"] == "partial"
    assert "news_context" in row["warning"]

