from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


FORBIDDEN_DATA_FIELDS = {
    "odds",
    "bookmaker",
    "bookmakers",
    "bet365",
    "b365",
    "bbmx",
    "bbav",
    "psh",
    "psd",
    "psa",
    "maxh",
    "maxd",
    "maxa",
    "avgh",
    "avgd",
    "avga",
    "bwh",
    "bwd",
    "bwa",
    "iwh",
    "iwd",
    "iwa",
    "whh",
    "whd",
    "wha",
    "vch",
    "vcd",
    "vca",
    "lbh",
    "lbd",
    "lba",
    "bwin",
    "pinnacle",
    "williamhill",
    "ladbrokes",
    "vcbet",
    "interwetten",
    "asian_handicap",
    "handicap",
    "over_under",
    "overunder",
    "closing_odds",
    "market",
    "provider_prediction",
    "prediction_endpoint",
}


@dataclass(frozen=True)
class SourceMetadata:
    source_name: str
    source_type: str
    priority: int
    data_level: str
    trust_tier: str
    raw_path: str
    cache_path: str
    processed_target: str
    access_method: str
    licence_note: str
    provenance_note: str
    safe_for_mvp: bool
    safe_for_live_mode: bool
    dependent_subsystems: tuple[str, ...]
    limitations: str
    forbidden_fields: tuple[str, ...] = tuple(sorted(FORBIDDEN_DATA_FIELDS))
    allow_scraping: bool = False
    licence_clear: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


SOURCE_REGISTRY: dict[str, SourceMetadata] = {
    "local_csv": SourceMetadata(
        source_name="local_csv",
        source_type="csv",
        priority=1,
        data_level="historical_results",
        trust_tier="tier_1_core_results",
        raw_path="data/raw/matches.csv",
        cache_path="cache/local_csv",
        processed_target="matches",
        access_method="local_file",
        licence_note="User-provided local file; user must have permission to use it.",
        provenance_note="Local CSV loaded from configured raw_matches_path.",
        safe_for_mvp=True,
        safe_for_live_mode=False,
        dependent_subsystems=("database", "team_elo", "rolling_form", "feature_table"),
        limitations="Only result fields and documented optional metadata are expected.",
    ),
    "football_data_co_uk": SourceMetadata(
        source_name="football_data_co_uk",
        source_type="csv_download",
        priority=2,
        data_level="historical_results_and_match_statistics",
        trust_tier="tier_1_core_results",
        raw_path="data/raw/football_data_co_uk",
        cache_path="cache/football_data_co_uk",
        processed_target="data/processed/football_data_co_uk_matches.csv",
        access_method="manual_download_or_allowed_csv_url",
        licence_note="Use only free CSV files in line with source terms.",
        provenance_note="May provide historical results and match stats; odds columns are forbidden.",
        safe_for_mvp=True,
        safe_for_live_mode=False,
        dependent_subsystems=("database", "team_elo", "rolling_form", "feature_table"),
        limitations="Allowed fields exclude all odds, bookmaker, market, and prediction columns.",
    ),
    "datahub_football": SourceMetadata(
        source_name="datahub_football",
        source_type="manual_dataset",
        priority=3,
        data_level="historical_results_and_match_statistics",
        trust_tier="tier_1_core_results",
        raw_path="data/raw/datahub_football",
        cache_path="cache/datahub_football",
        processed_target="data/processed/datahub_football_matches.csv",
        access_method="manual_download",
        licence_note="Record dataset-specific licence before use.",
        provenance_note="Some datasets may derive from Football-Data.co.uk; do not count duplicates as independent evidence.",
        safe_for_mvp=True,
        safe_for_live_mode=False,
        dependent_subsystems=("database", "team_elo", "rolling_form"),
        limitations="Requires provenance review per dataset.",
    ),
    "engsoccerdata": SourceMetadata(
        source_name="engsoccerdata",
        source_type="manual_dataset",
        priority=4,
        data_level="deep_historical_results",
        trust_tier="tier_1_core_results",
        raw_path="data/raw/engsoccerdata",
        cache_path="cache/engsoccerdata",
        processed_target="data/processed/engsoccerdata_matches.csv",
        access_method="manual_download",
        licence_note="Respect package and dataset licence obligations, including non-commercial/GPL terms where applicable.",
        provenance_note="Use mainly for deep historical result baselines and long-term Elo state.",
        safe_for_mvp=True,
        safe_for_live_mode=False,
        dependent_subsystems=("database", "team_elo"),
        limitations="Coverage may be England-focused and schema varies by export.",
    ),
    "openfootball": SourceMetadata(
        source_name="openfootball",
        source_type="future_manual_dataset",
        priority=5,
        data_level="historical_results",
        trust_tier="tier_1_core_results",
        raw_path="data/raw/openfootball",
        cache_path="cache/openfootball",
        processed_target="data/processed/openfootball_matches.csv",
        access_method="manual_download",
        licence_note="Review repository licence before ingestion.",
        provenance_note="Future manual historical-results source.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=("database", "team_elo"),
        limitations="Not implemented in MVP.",
    ),
    "international_results": SourceMetadata(
        source_name="international_results",
        source_type="future_manual_dataset",
        priority=6,
        data_level="international_historical_results",
        trust_tier="tier_1_core_results",
        raw_path="data/raw/international_results",
        cache_path="cache/international_results",
        processed_target="data/processed/international_results.csv",
        access_method="manual_download",
        licence_note="Review dataset licence before ingestion.",
        provenance_note="Future manual international-results source.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=("database", "team_elo"),
        limitations="Not implemented in MVP.",
    ),
    "statsbomb_open_data": SourceMetadata(
        source_name="statsbomb_open_data",
        source_type="open_event_dataset",
        priority=20,
        data_level="event_lineup_xg_freeze_frame",
        trust_tier="tier_3_event_and_lineup_data",
        raw_path="data/raw/statsbomb_open_data",
        cache_path="cache/statsbomb_open_data",
        processed_target="data/processed/statsbomb_events",
        access_method="local_file",
        licence_note="Use only locally available open data under StatsBomb terms.",
        provenance_note="Later event, lineup, xG, and freeze-frame data.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=("events", "positioning", "credit_engine"),
        limitations="Advanced modules must warn when this data is missing.",
    ),
    "wyscout_public_data": SourceMetadata(
        source_name="wyscout_public_data",
        source_type="open_event_dataset",
        priority=21,
        data_level="event_data_experiments",
        trust_tier="tier_3_event_and_lineup_data",
        raw_path="data/raw/wyscout_public_data",
        cache_path="cache/wyscout_public_data",
        processed_target="data/processed/wyscout_events",
        access_method="local_file",
        licence_note="Use only public data with permission and documented terms.",
        provenance_note="Later event-data experiments.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=("events", "sequence_credit"),
        limitations="Not production input until validated.",
    ),
    "kaggle_european_soccer_database": SourceMetadata(
        source_name="kaggle_european_soccer_database",
        source_type="optional_experimental_dataset",
        priority=30,
        data_level="match_stats_events_proxy_player_attributes",
        trust_tier="tier_2_match_statistics",
        raw_path="data/raw/kaggle_european_soccer_database",
        cache_path="cache/kaggle_european_soccer_database",
        processed_target="data/processed/kaggle_european_soccer",
        access_method="manual_download",
        licence_note="Use only if the dataset licence permits.",
        provenance_note="Optional experimental source; EA/FIFA attributes are proxy-only.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=("events", "player_value", "positioning"),
        limitations="Do not treat proxy attributes as official player quality truth.",
    ),
    "kaggle_ea_fifa_player_attributes": SourceMetadata(
        source_name="kaggle_ea_fifa_player_attributes",
        source_type="proxy_experimental_dataset",
        priority=40,
        data_level="proxy_player_attributes",
        trust_tier="tier_5_proxy_or_experimental",
        raw_path="data/raw/kaggle_ea_fifa_player_attributes",
        cache_path="cache/kaggle_ea_fifa_player_attributes",
        processed_target="data/processed/kaggle_proxy_player_attributes.csv",
        access_method="manual_download",
        licence_note="Use only if permitted by dataset licence.",
        provenance_note="Proxy-only player attributes; never official quality truth.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=("player_value",),
        limitations="Must not update production player Elo without validation and promotion approval.",
    ),
    "football_data_org_api": SourceMetadata(
        source_name="football_data_org_api",
        source_type="official_api",
        priority=50,
        data_level="fixtures_live_scores_standings_squads",
        trust_tier="tier_4_live_api_data",
        raw_path="cache/football_data_org/raw",
        cache_path="cache/football_data_org",
        processed_target="data/processed/football_data_org",
        access_method="official_api_env_key",
        licence_note="Use official API access only and respect plan limits.",
        provenance_note="Fixtures, live scores, standings, and squads where lawfully available.",
        safe_for_mvp=False,
        safe_for_live_mode=True,
        dependent_subsystems=("api", "live_prediction"),
        limitations="Requires FOOTBALL_DATA_ORG_API_KEY, caching, and rate-limit protection.",
    ),
    "api_football": SourceMetadata(
        source_name="api_football",
        source_type="official_api",
        priority=51,
        data_level="live_events_lineups_injuries_match_statistics",
        trust_tier="tier_4_live_api_data",
        raw_path="cache/api_football/raw",
        cache_path="cache/api_football",
        processed_target="data/processed/api_football",
        access_method="official_api_env_key",
        licence_note="Use official API access only and respect request limits.",
        provenance_note="Live events, lineups, injuries, and match stats. Prediction-related endpoints are forbidden.",
        safe_for_mvp=False,
        safe_for_live_mode=True,
        dependent_subsystems=("api", "live_prediction", "news_context"),
        limitations="Odds, bookmakers, predictions, and related endpoints are permanently disabled.",
    ),
    "manual_news": SourceMetadata(
        source_name="manual_news",
        source_type="manual_text",
        priority=60,
        data_level="news_context",
        trust_tier="tier_4_live_api_data",
        raw_path="data/raw/manual_news",
        cache_path="cache/manual_news",
        processed_target="data/processed/manual_news",
        access_method="manual_allowed_text",
        licence_note="Use manually saved or allowed text sources only.",
        provenance_note="Later context source with timestamps and evidence items.",
        safe_for_mvp=False,
        safe_for_live_mode=True,
        dependent_subsystems=("news_context",),
        limitations="No paywall bypass and no unsafe scraping.",
    ),
    "forbidden_data": SourceMetadata(
        source_name="forbidden_data",
        source_type="forbidden",
        priority=999,
        data_level="forbidden_data",
        trust_tier="forbidden_data",
        raw_path="",
        cache_path="",
        processed_target="",
        access_method="blocked",
        licence_note="Blocked by project constitution.",
        provenance_note="Covers betting odds, bookmaker odds, Asian handicap, over/under, closing odds, prediction endpoints, unsafe scraped data, and paywalled data without permission.",
        safe_for_mvp=False,
        safe_for_live_mode=False,
        dependent_subsystems=tuple(),
        limitations="Must never be ingested.",
        allow_scraping=False,
        licence_clear=False,
    ),
}


TRUST_TIERS: dict[str, tuple[str, ...]] = {
    "tier_1_core_results": (
        "local_csv",
        "football_data_co_uk",
        "datahub_football",
        "engsoccerdata",
        "openfootball",
        "international_results",
    ),
    "tier_2_match_statistics": ("football_data_co_uk", "datahub_football", "kaggle_european_soccer_database"),
    "tier_3_event_and_lineup_data": ("statsbomb_open_data", "wyscout_public_data", "kaggle_european_soccer_database"),
    "tier_4_live_api_data": ("football_data_org_api", "api_football", "manual_news"),
    "tier_5_proxy_or_experimental": ("kaggle_ea_fifa_player_attributes",),
    "forbidden_data": ("forbidden_data",),
}


def list_supported_sources() -> list[str]:
    return sorted(name for name in SOURCE_REGISTRY if name != "forbidden_data")


def get_source_metadata(source_name: str) -> dict[str, Any]:
    try:
        return SOURCE_REGISTRY[source_name].to_dict()
    except KeyError as exc:
        raise ValueError(f"Unknown data source: {source_name}") from exc


def validate_source_allowed(source_name: str) -> SourceMetadata:
    try:
        metadata = SOURCE_REGISTRY[source_name]
    except KeyError as exc:
        raise ValueError(f"Unknown data source: {source_name}") from exc
    if metadata.source_type == "forbidden":
        raise ValueError(f"Forbidden data source is blocked: {source_name}")
    if metadata.allow_scraping:
        raise ValueError(f"Unsafe scraping is not allowed for source: {source_name}")
    if not metadata.licence_clear:
        raise ValueError(f"Source licence is unclear or blocked: {source_name}")
    if not metadata.licence_note or "unclear" in metadata.licence_note.lower():
        raise ValueError(f"Source requires clear licence metadata before use: {source_name}")
    return metadata


def get_raw_path(source_name: str) -> Path:
    return Path(validate_source_allowed(source_name).raw_path)


def get_processed_target(source_name: str) -> Path:
    return Path(validate_source_allowed(source_name).processed_target)


def get_forbidden_fields(source_name: str) -> tuple[str, ...]:
    return validate_source_allowed(source_name).forbidden_fields


def get_source_trust_tier(source_name: str) -> str:
    return validate_source_allowed(source_name).trust_tier
