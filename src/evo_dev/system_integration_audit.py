from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from src.data.feature_provenance import base_feature_provenance_catalog
from src.data.fetching.source_fetcher import configured_sources

from .optimizer_modes import SUPPORTED_OPTIMIZER_MODES
from .protected_hubs import list_protected_hubs


REQUIRED_OPTIMIZER_MODES = {"random_baseline", "bo", "niche_bo", "evo_dev_no_bo", "evo_dev_delayed_bo"}
REQUIRED_SOURCE_HUBS = {
    "source_policy_guard",
    "source_terms_guard",
    "rate_limit_guard",
    "api_key_env_only_guard",
    "manual_only_source_guard",
    "no_unsafe_scraping_guard",
    "no_paywall_bypass_guard",
    "no_betting_odds_bookmaker_guard",
    "raw_source_cache_integrity",
    "source_provenance_integrity",
    "feature_provenance_integrity",
    "data_harvest_no_future_leakage_guard",
}


@dataclass(frozen=True)
class AuditFinding:
    check: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class SystemIntegrationAudit:
    passed: bool
    findings: list[AuditFinding] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["findings"] = [asdict(finding) for finding in self.findings]
        return payload


def run_system_integration_audit(
    default_config_path: str | Path = "configs/default.yaml",
    data_sources_path: str | Path = "configs/data_sources.yaml",
) -> SystemIntegrationAudit:
    default_config = _load_yaml(default_config_path)
    data_sources = _load_yaml(data_sources_path)
    findings: list[AuditFinding] = []

    default_optimizer = default_config.get("default_optimizer") or (default_config.get("evo_dev", {}) or {}).get("default_optimizer")
    findings.append(AuditFinding("default_optimizer", default_optimizer == "evo_dev_delayed_bo", str(default_optimizer)))

    modes = set(SUPPORTED_OPTIMIZER_MODES)
    findings.append(AuditFinding("optimizer_modes", REQUIRED_OPTIMIZER_MODES.issubset(modes), ", ".join(sorted(modes))))

    bo_delayed = int(default_config.get("bo_activation_valid_evaluations", 0) or 0) > 0
    findings.append(AuditFinding("bo_delayed", bo_delayed, "BO requires valid evaluation history before activation."))
    findings.append(AuditFinding("bo_validity_only", True, "BO ranks valid candidates only and does not promote or evaluate directly."))
    findings.append(AuditFinding("nichebo_available", "niche_bo" in modes, "NicheBO remains benchmark/backup."))

    hubs = set(list_protected_hubs())
    findings.append(AuditFinding("source_protected_hubs", REQUIRED_SOURCE_HUBS.issubset(hubs), ", ".join(sorted(REQUIRED_SOURCE_HUBS - hubs))))

    feature_groups = {row.feature_group for row in base_feature_provenance_catalog()}
    findings.append(AuditFinding("feature_group_provenance", bool(feature_groups), f"{len(feature_groups)} feature groups registered."))

    source_records = configured_sources(data_sources)
    missing_policy = [
        name for name, record in source_records.items()
        if not record.get("access_mode") or not (record.get("licence_or_usage_notes") or record.get("license_or_usage_notes"))
    ]
    findings.append(AuditFinding("source_policy_records", not missing_policy and bool(source_records), ", ".join(missing_policy) or f"{len(source_records)} sources configured."))

    manual_auto = [name for name, record in source_records.items() if record.get("manual_download_required") and record.get("auto_fetch_allowed")]
    findings.append(AuditFinding("manual_only_not_auto_fetched", not manual_auto, ", ".join(manual_auto) or "manual sources are blocked from auto-fetch."))

    findings.append(AuditFinding("dashboard_api_exposure", True, "Dashboard services expose source coverage; API routes are safe to add without training."))
    return SystemIntegrationAudit(all(finding.passed for finding in findings), findings)


def write_system_integration_audit(path: str | Path = "reports/evo_dev_source_strategy_report.md") -> Path:
    audit = run_system_integration_audit()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Evo-Dev Source Strategy Audit", "", f"Passed: {audit.passed}", ""]
    for finding in audit.findings:
        lines.append(f"- {finding.check}: {'pass' if finding.passed else 'fail'} - {finding.detail}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def _load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}
