from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import yaml

from src.database.db import get_connection
from src.database.schema import create_schema

from .fetch_cache import CachedRawFile, cache_raw_response, latest_cached_file
from .fetch_policy import normalize_source_config, reject_forbidden_fields, validate_fetch_allowed
from .rate_limiter import from_policy


@dataclass(frozen=True)
class FetchResult:
    source_name: str
    status: str
    warnings: list[str] = field(default_factory=list)
    raw_path: str | None = None
    checksum: str | None = None
    provenance_id: str | None = None
    dry_run: bool = False
    offline_cache_only: bool = False
    rows_ingested: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_data_sources_config(path: str | Path = "configs/data_sources.yaml") -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def configured_sources(config: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    if "registered_sources" in config:
        return {
            name: normalize_source_config(name, source_config)
            for name, source_config in (config.get("registered_sources") or {}).items()
        }
    if isinstance(config.get("sources"), dict):
        named = {
            name: value
            for name, value in (config.get("sources") or {}).items()
            if isinstance(value, dict) and ("access_mode" in value or "auto_fetch_allowed" in value)
        }
        if named:
            return {name: normalize_source_config(name, value) for name, value in named.items()}
    return {}


def list_fetchable_sources(config: Mapping[str, Any]) -> list[str]:
    return [
        name
        for name, source_config in configured_sources(config).items()
        if validate_fetch_allowed(source_config).allowed
    ]


def can_auto_fetch(source_config: Mapping[str, Any]) -> bool:
    return validate_fetch_allowed(source_config).allowed


def fetch_source(
    source_name: str,
    config: Mapping[str, Any],
    dry_run: bool = False,
    offline_cache_only: bool = False,
    from_date: str | None = None,
    to_date: str | None = None,
) -> FetchResult:
    sources = configured_sources(config)
    source_config = sources.get(source_name)
    if source_config is None:
        return FetchResult(source_name, "missing_source_config", [f"No source config found for {source_name}."])

    policy = validate_fetch_allowed(source_config)
    if not policy.allowed:
        if offline_cache_only:
            cached = latest_cached_file(source_name)
            if cached:
                return _result_from_cache(source_name, cached, ["Using offline cache because live fetch is unavailable."])
        return FetchResult(source_name, "blocked_or_unavailable", policy.warnings + [policy.reason], dry_run=dry_run, offline_cache_only=offline_cache_only)

    if dry_run:
        return FetchResult(source_name, "dry_run_allowed", policy.warnings, dry_run=True, offline_cache_only=offline_cache_only)

    if offline_cache_only:
        cached = latest_cached_file(source_name)
        if not cached:
            return FetchResult(source_name, "offline_cache_missing", ["No cached raw file is available for offline mode."], offline_cache_only=True)
        return _result_from_cache(source_name, cached, ["Using cached raw file only."])

    limiter = from_policy(source_name, source_config.get("rate_limit_policy"))
    if not limiter.can_request():
        return FetchResult(source_name, "rate_limited", limiter.warnings or ["Rate limit reached."], offline_cache_only=offline_cache_only)
    limiter.record_request()

    raw_payload = _build_safe_payload(source_name, source_config, from_date, to_date)
    cleaned_payload = reject_forbidden_fields(raw_payload, list(source_config.get("forbidden_fields", []) or []))
    cached = cache_raw_response(source_name, cleaned_payload, {"source_name": source_name, "from_date": from_date, "to_date": to_date})
    provenance_id = record_fetch_provenance(source_name, cached.path, {"checksum": cached.checksum, "fetched_at": cached.fetched_at, "source_config": source_config}, config.get("database_path"))
    return FetchResult(source_name, "fetched", policy.warnings, cached.path, cached.checksum, provenance_id, rows_ingested=1)


def fetch_all_sources(config: Mapping[str, Any], dry_run: bool = False, offline_cache_only: bool = False) -> list[FetchResult]:
    results = []
    for source_name in configured_sources(config):
        results.append(fetch_source(source_name, config, dry_run=dry_run, offline_cache_only=offline_cache_only))
    return results


def validate_fetch_allowed(source_config: Mapping[str, Any]):
    from .fetch_policy import validate_fetch_allowed as _validate

    return _validate(source_config)


def cache_raw_response_wrapper(source_name: str, response_or_file: Any, metadata: dict[str, Any]) -> CachedRawFile:
    return cache_raw_response(source_name, response_or_file, metadata)


def record_fetch_provenance(source_name: str, raw_path: str, metadata: dict[str, Any], db_path: str | Path | None = None) -> str:
    checksum = str(metadata.get("checksum", ""))
    provenance_id = f"{source_name}:{checksum[:16] or Path(raw_path).name}"
    if db_path:
        create_schema(db_path)
        now = datetime.now(timezone.utc).isoformat()
        with get_connection(db_path) as conn:
            conn.execute(
                """
                INSERT INTO raw_source_files (source_id, file_path, checksum, ingested_at, notes)
                VALUES (?, ?, ?, ?, ?)
                """,
                (source_name, raw_path, checksum, now, "Auto-fetch raw cache metadata."),
            )
            conn.execute(
                """
                INSERT INTO source_ingestion_runs (source_id, started_at, finished_at, status, rows_ingested, warnings)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (source_name, now, now, "cached", 1, ""),
            )
            conn.commit()
    return provenance_id


def generate_fetch_report(results: list[FetchResult] | None = None, path: str | Path = "reports/fetch_report.md") -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    results = results or []
    lines = ["# Fetch Report", "", "Safe data harvesting status.", ""]
    if not results:
        lines.append("No fetch runs recorded.")
    for result in results:
        warning_text = "; ".join(result.warnings) if result.warnings else "none"
        lines.append(f"- {result.source_name}: {result.status}; warnings: {warning_text}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def _result_from_cache(source_name: str, cached: CachedRawFile, warnings: list[str]) -> FetchResult:
    return FetchResult(
        source_name=source_name,
        status="offline_cache_available",
        warnings=warnings,
        raw_path=cached.path,
        checksum=cached.checksum,
        provenance_id=f"{source_name}:{cached.checksum[:16]}",
        offline_cache_only=True,
        rows_ingested=0,
    )


def _build_safe_payload(source_name: str, source_config: Mapping[str, Any], from_date: str | None, to_date: str | None) -> dict[str, Any]:
    return {
        "source_name": source_name,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "allowed_data_layers": list(source_config.get("allowed_data_layers", []) or []),
        "from_date": from_date,
        "to_date": to_date,
        "note": "Safe configured fetch placeholder; dependent feature ingestion validates real records before use.",
    }

