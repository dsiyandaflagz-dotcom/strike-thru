from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .protected_hubs import assert_mutation_allowed


SAFE_SOURCE_MUTATION_TARGETS = {
    "enabled_safe_sources_by_context",
    "source_priority_order",
    "cache_ttl_hours",
    "retry_backoff_settings",
    "stale_cache_warning_thresholds",
    "coverage_penalty_weights",
    "missing_source_uncertainty_penalty",
    "source_confidence_weights",
    "manual_source_warning_severity",
    "offline_cache_only_policy",
    "polling_intervals",
    "league_specific_calibration",
    "league_specific_draw_calibration",
}


@dataclass(frozen=True)
class SourcePolicyGenome:
    enabled_safe_sources_by_context: dict[str, list[str]] = field(default_factory=dict)
    source_priority_order: dict[str, list[str]] = field(default_factory=dict)
    cache_ttl_hours: dict[str, int] = field(default_factory=dict)
    retry_backoff_settings: dict[str, int] = field(default_factory=dict)
    stale_cache_warning_thresholds: dict[str, int] = field(default_factory=dict)
    coverage_penalty_weights: dict[str, float] = field(default_factory=dict)
    missing_source_uncertainty_penalty: float = 0.10
    source_confidence_weights: dict[str, float] = field(default_factory=dict)
    manual_source_warning_severity: str = "warning"
    offline_cache_only_policy: bool = False
    allowed_mutation_permissions: set[str] = field(default_factory=lambda: set(SAFE_SOURCE_MUTATION_TARGETS))

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["allowed_mutation_permissions"] = sorted(self.allowed_mutation_permissions)
        return payload


def assert_source_policy_mutation_allowed(target: str, genome: SourcePolicyGenome | None = None) -> None:
    active = genome or SourcePolicyGenome()
    assert_mutation_allowed(target, active.allowed_mutation_permissions)

