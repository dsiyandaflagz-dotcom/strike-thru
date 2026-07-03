from src.data_ingestion.source_registry import TRUST_TIERS, get_source_trust_tier


def test_source_trust_tiers_are_available() -> None:
    assert get_source_trust_tier("local_csv") == "tier_1_core_results"
    assert get_source_trust_tier("engsoccerdata") == "tier_1_core_results"
    assert get_source_trust_tier("football_data_org_api") == "tier_4_live_api_data"
    assert "datahub_football" in TRUST_TIERS["tier_1_core_results"]
    assert "kaggle_ea_fifa_player_attributes" in TRUST_TIERS["tier_5_proxy_or_experimental"]

