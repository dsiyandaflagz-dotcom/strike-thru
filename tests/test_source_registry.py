from src.data_ingestion.source_registry import (
    get_forbidden_fields,
    get_processed_target,
    get_raw_path,
    get_source_metadata,
    list_supported_sources,
    validate_source_allowed,
)


def test_source_registry_exposes_required_sources() -> None:
    sources = set(list_supported_sources())
    assert {
        "local_csv",
        "football_data_co_uk",
        "datahub_football",
        "engsoccerdata",
        "football_data_org_api",
        "api_football",
    }.issubset(sources)

    metadata = get_source_metadata("football_data_co_uk")
    assert metadata["safe_for_mvp"] is True
    assert metadata["access_method"] in {"manual_download_or_allowed_csv_url", "manual_download"}
    assert metadata["licence_note"]
    assert metadata["provenance_note"]
    assert get_raw_path("local_csv").as_posix().endswith("data/raw/matches.csv")
    assert get_processed_target("football_data_co_uk").as_posix().endswith(".csv")
    assert "b365" in get_forbidden_fields("football_data_co_uk")


def test_source_registry_blocks_forbidden_data() -> None:
    try:
        validate_source_allowed("forbidden_data")
    except ValueError as exc:
        assert "Forbidden data source" in str(exc)
    else:
        raise AssertionError("forbidden_data should be blocked")

