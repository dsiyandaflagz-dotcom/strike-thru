from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection
from src.database.schema import create_schema


COVERAGE_STATUSES = {
    "available",
    "partial",
    "missing",
    "blocked",
    "unverified",
    "deprecated",
    "manual_only",
}

BLOCKED_SOURCE_TOKENS = {"bet", "odds", "bookmaker", "wager", "stake", "profit", "prediction_endpoint"}


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    source_name: str
    adapter_name: str
    source_type: str
    data_layers_supported: list[str]
    coverage_notes: str
    license_or_usage_notes: str
    reliability_tier: str
    requires_api_key: bool = False
    is_free: bool = True
    is_manual: bool = False
    is_blocked: bool = False
    blocked_reason: str = ""
    access_mode: str = "manual_csv"
    auto_fetch_allowed: bool = False
    manual_download_required: bool = True
    api_key_env_var: str = ""
    rate_limit_policy: dict[str, Any] = field(default_factory=lambda: {"requests_per_minute": 10, "backoff_seconds": 60})
    cache_ttl_hours: int = 24
    source_url: str = ""
    terms_url: str = ""
    fetch_priority: int = 100
    fetch_status: str = "not_attempted"
    last_fetch_attempt_at: str = ""
    last_successful_fetch_at: str = ""
    failure_reason: str = ""
    forbidden_fields: list[str] = field(default_factory=lambda: ["odds", "bookmaker", "prediction", "market", "stake", "profit", "tip"])
    allowed_data_layers: list[str] = field(default_factory=list)
    offline_cache_available: bool = False
    raw_cache_path: str = ""
    last_verified_at: str = field(default_factory=lambda: datetime.now(timezone.utc).date().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _record(adapter_name: str, layers: list[str], tier: str, notes: str, *,
            source_name: str | None = None, source_type: str = "public_data",
            requires_api_key: bool = False, is_free: bool = True, is_manual: bool = False,
            is_blocked: bool = False, blocked_reason: str = "", access_mode: str | None = None,
            auto_fetch_allowed: bool | None = None, manual_download_required: bool | None = None,
            api_key_env_var: str = "", source_url: str = "", terms_url: str = "",
            fetch_priority: int = 100) -> SourceRecord:
    mode = access_mode or ("blocked" if is_blocked else "manual_download" if is_manual else "manual_csv")
    auto_allowed = bool(auto_fetch_allowed) if auto_fetch_allowed is not None else mode in {"automatic_api", "automatic_static_file", "automatic_git_clone"}
    manual_required = bool(manual_download_required) if manual_download_required is not None else mode in {"manual_download", "manual_csv"}
    return SourceRecord(
        source_id=adapter_name,
        source_name=source_name or adapter_name,
        adapter_name=adapter_name,
        source_type=source_type,
        data_layers_supported=layers,
        coverage_notes=notes,
        license_or_usage_notes="Respect source terms, licenses, caching, and rate limits.",
        reliability_tier=tier,
        requires_api_key=requires_api_key,
        is_free=is_free,
        is_manual=is_manual,
        is_blocked=is_blocked,
        blocked_reason=blocked_reason,
        access_mode=mode,
        auto_fetch_allowed=auto_allowed,
        manual_download_required=manual_required,
        api_key_env_var=api_key_env_var,
        source_url=source_url,
        terms_url=terms_url,
        fetch_priority=fetch_priority,
        allowed_data_layers=layers,
        raw_cache_path=f"data/raw/{adapter_name}",
    )


SOURCE_REGISTRY: dict[str, SourceRecord] = {
    "openfootball_football_json": _record("openfootball_football_json", ["match_results", "fixtures", "competition_context"], "tier_1_structured_public", "Open football JSON results coverage varies by competition."),
    "openfootball_football_db": _record("openfootball_football_db", ["match_results", "fixtures"], "tier_1_structured_public", "Open football database style public results."),
    "openfootball_worldcup_json": _record("openfootball_worldcup_json", ["match_results", "fixtures", "national_team_context"], "tier_1_structured_public", "World Cup public results."),
    "openfootball_euro_json": _record("openfootball_euro_json", ["match_results", "fixtures", "national_team_context"], "tier_1_structured_public", "Euro public results."),
    "martj_international_results": _record("martj_international_results", ["match_results", "international_context"], "tier_1_structured_public", "International results dataset."),
    "engsoccerdata": _record("engsoccerdata", ["match_results", "fixtures"], "tier_1_structured_public", "Historical English football results."),
    "football_data_org": _record("football_data_org", ["fixtures", "standings", "match_results", "teams", "squads"], "tier_2_api_public", "Requires legal API key when configured.", requires_api_key=True, access_mode="automatic_api", api_key_env_var="FOOTBALL_DATA_ORG_API_KEY", source_url="https://api.football-data.org", terms_url="https://www.football-data.org/documentation/quickstart"),
    "statsbomb_open_data": _record("statsbomb_open_data", ["events", "passes", "shots", "lineups", "positional_freeze_frame"], "tier_1_structured_public", "Open event data for selected competitions.", is_manual=True, access_mode="manual_download", auto_fetch_allowed=False, manual_download_required=True),
    "statsbombpy": _record("statsbombpy", ["events", "passes", "shots", "lineups", "positional_freeze_frame"], "tier_2_adapter", "Adapter for StatsBomb data access; use only permitted open data unless configured."),
    "wyscout_public_event_dataset": _record("wyscout_public_event_dataset", ["events", "passes", "shots", "duels"], "tier_2_public_event_sample", "Public event dataset has provider-specific definitions.", is_manual=True, access_mode="manual_download", auto_fetch_allowed=False, manual_download_required=True),
    "metrica_sample_tracking_data": _record("metrica_sample_tracking_data", ["tracking", "positional_freeze_frame"], "tier_2_public_sample", "Sample tracking data only, not broad coverage.", is_manual=True, access_mode="manual_download", auto_fetch_allowed=False, manual_download_required=True),
    "friends_of_tracking_laurie_on_tracking": _record("friends_of_tracking_laurie_on_tracking", ["tracking", "tactical_shape"], "tier_2_public_sample", "Educational tracking samples."),
    "soccerdata": _record("soccerdata", ["standings", "external_rankings", "aggregate_passing"], "tier_2_adapter", "Aggregator adapter; respect individual source terms."),
    "worldfootballR": _record("worldfootballR", ["match_results", "fixtures", "standings"], "tier_2_adapter", "R ecosystem data access; provenance required."),
    "understat": _record("understat", ["xg", "shots"], "tier_3_unverified_public", "Public xG-like source; verify terms and coverage before use."),
    "clubelo": _record("clubelo", ["external_rankings", "elo_strength"], "tier_2_public_rankings", "External Elo rankings; use as pre-match only by as_of_date.", access_mode="automatic_static_file", auto_fetch_allowed=True, manual_download_required=False, source_url="https://clubelo.com"),
    "fifa_world_ranking": _record("fifa_world_ranking", ["external_rankings", "national_team_context"], "tier_2_public_rankings", "National team ranking snapshots."),
    "uefa_coefficients": _record("uefa_coefficients", ["external_rankings", "competition_context"], "tier_2_public_rankings", "UEFA coefficient snapshots."),
    "wikidata_sparql": _record("wikidata_sparql", ["team_identity", "player_identity", "manager_context", "transfer_context"], "tier_1_structured_public", "Structured public metadata; verify claims.", access_mode="automatic_api", auto_fetch_allowed=True, manual_download_required=False, source_url="https://query.wikidata.org/sparql"),
    "gdelt": _record("gdelt", ["news_context"], "tier_2_news_discovery", "Broad news discovery; noisy and needs evidence checks.", access_mode="automatic_api", auto_fetch_allowed=True, manual_download_required=False, source_url="https://api.gdeltproject.org"),
    "guardian_open_platform": _record("guardian_open_platform", ["news_context"], "tier_2_news_discovery", "Requires configured API key for permitted usage.", requires_api_key=True, access_mode="automatic_api", api_key_env_var="GUARDIAN_API_KEY", source_url="https://open-platform.theguardian.com"),
    "official_club_sources": _record("official_club_sources", ["news_context", "injury_suspension_context", "manager_context"], "tier_0_official", "High-confidence official club context."),
    "official_league_sources": _record("official_league_sources", ["fixtures", "news_context", "standings"], "tier_0_official", "High-confidence official league context."),
    "official_federation_sources": _record("official_federation_sources", ["fixtures", "national_team_context", "international_squad_context"], "tier_0_official", "High-confidence official federation context."),
    "manual_csv": _record("manual_csv", ["match_results", "news_context", "manager_context", "transfer_context"], "tier_3_manual_csv", "User-provided verified overrides.", is_manual=True, access_mode="manual_csv", auto_fetch_allowed=False, manual_download_required=True),
    "club_annual_reports": _record("club_annual_reports", ["financial_proxy_context"], "tier_1_structured_public", "Official financial source where available."),
    "deloitte_money_league": _record("deloitte_money_league", ["financial_proxy_context"], "tier_2_public_reports", "Financial proxy report; not exact budgets."),
    "uefa_finance_reports": _record("uefa_finance_reports", ["financial_proxy_context"], "tier_2_public_reports", "Finance reports, coverage varies."),
    "blocked_betting_source": _record("blocked_betting_source", [], "blocked", "Blocked by project policy.", source_type="blocked", is_free=False, is_blocked=True, access_mode="blocked", auto_fetch_allowed=False, manual_download_required=False, blocked_reason="Betting, odds, bookmaker, wager, stake, profit, and prediction endpoint sources are forbidden."),
}


def list_sources() -> list[SourceRecord]:
    return list(SOURCE_REGISTRY.values())


def get_source(adapter_name: str) -> SourceRecord:
    if _looks_blocked(adapter_name):
        return SOURCE_REGISTRY["blocked_betting_source"]
    try:
        return SOURCE_REGISTRY[adapter_name]
    except KeyError as exc:
        raise ValueError(f"Unknown data source adapter: {adapter_name}") from exc


def validate_source(adapter_name: str) -> SourceRecord:
    record = get_source(adapter_name)
    if record.is_blocked:
        raise ValueError(f"Blocked data source: {adapter_name}. {record.blocked_reason}")
    return record


def sources_for_feature_group(feature_group: str) -> list[SourceRecord]:
    return [record for record in list_sources() if feature_group in record.data_layers_supported and not record.is_blocked]


def seed_source_registry(db_path: str | Path) -> int:
    create_schema(db_path)
    rows = []
    for record in list_sources():
        payload = record.to_dict()
        rows.append((
            payload["source_id"],
            payload["source_name"],
            payload["adapter_name"],
            payload["source_type"],
            ",".join(payload["data_layers_supported"]),
            payload["coverage_notes"],
            payload["license_or_usage_notes"],
            payload["reliability_tier"],
            int(payload["requires_api_key"]),
            int(payload["is_free"]),
            int(payload["is_manual"]),
            int(payload["is_blocked"]),
            payload["blocked_reason"],
            payload["access_mode"],
            int(payload["auto_fetch_allowed"]),
            int(payload["manual_download_required"]),
            payload["api_key_env_var"],
            json.dumps(payload["rate_limit_policy"], sort_keys=True),
            int(payload["cache_ttl_hours"]),
            payload["source_url"],
            payload["terms_url"],
            int(payload["fetch_priority"]),
            payload["fetch_status"],
            payload["last_fetch_attempt_at"],
            payload["last_successful_fetch_at"],
            payload["failure_reason"],
            ",".join(payload["forbidden_fields"]),
            ",".join(payload["allowed_data_layers"]),
            int(payload["offline_cache_available"]),
            payload["raw_cache_path"],
            payload["last_verified_at"],
        ))
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO source_registry (
                source_id, source_name, adapter_name, source_type, data_layers_supported,
                coverage_notes, license_or_usage_notes, reliability_tier, requires_api_key,
                is_free, is_manual, is_blocked, blocked_reason, access_mode, auto_fetch_allowed,
                manual_download_required, api_key_env_var, rate_limit_policy, cache_ttl_hours,
                source_url, terms_url, fetch_priority, fetch_status, last_fetch_attempt_at,
                last_successful_fetch_at, failure_reason, forbidden_fields, allowed_data_layers,
                offline_cache_available, raw_cache_path, last_verified_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    return len(rows)


def write_registry_report(path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Full Data Source Registry", ""]
    for record in list_sources():
        status = "blocked" if record.is_blocked else "available_or_configurable"
        lines.append(f"- **{record.adapter_name}** ({status}): {', '.join(record.data_layers_supported) or 'no usable layers'}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def registry_dataframe() -> pd.DataFrame:
    return pd.DataFrame([record.to_dict() for record in list_sources()])


def _looks_blocked(value: str) -> bool:
    normalized = str(value).lower()
    return any(token in normalized for token in BLOCKED_SOURCE_TOKENS)
