from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .source_fetch_mistakes import source_mistake_actions
from .source_policy_genome import SourcePolicyGenome, assert_source_policy_mutation_allowed


@dataclass(frozen=True)
class SourceStrategyMutationPlan:
    mistake_code: str
    status: str
    actions: list[str]
    mutation_targets: list[str]
    notes: list[str]
    kill_candidate: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


MISTAKE_TO_TARGETS = {
    "SOURCE_FETCH_FAILED": ["source_priority_order", "missing_source_uncertainty_penalty"],
    "SOURCE_RATE_LIMITED": ["cache_ttl_hours", "retry_backoff_settings"],
    "SOURCE_API_KEY_MISSING": ["enabled_safe_sources_by_context", "manual_source_warning_severity"],
    "SOURCE_COVERAGE_TOO_LOW": ["coverage_penalty_weights", "missing_source_uncertainty_penalty"],
    "SOURCE_STALENESS_HIGH": ["stale_cache_warning_thresholds", "cache_ttl_hours"],
    "LIVE_DATA_STALE": ["polling_intervals", "stale_cache_warning_thresholds"],
    "TOP5_SOURCE_COVERAGE_GAP": ["source_priority_order", "coverage_penalty_weights"],
}


def build_source_strategy_mutation_plan(code: str, genome: SourcePolicyGenome | None = None) -> SourceStrategyMutationPlan:
    if code in {"AUTO_FETCH_ATTEMPTED_MANUAL_ONLY_SOURCE", "FORBIDDEN_FIELD_FETCHED", "FORBIDDEN_SOURCE_ATTEMPTED", "FETCHED_DATA_USED_WITHOUT_AS_OF_DATE"}:
        return SourceStrategyMutationPlan(code, "killed", source_mistake_actions(code), [], ["Safety violation kills candidate."], True)
    active = genome or SourcePolicyGenome()
    targets = MISTAKE_TO_TARGETS.get(code, ["missing_source_uncertainty_penalty"])
    allowed: list[str] = []
    notes: list[str] = []
    for target in targets:
        try:
            assert_source_policy_mutation_allowed(target, active)
            allowed.append(target)
        except ValueError as exc:
            notes.append(str(exc))
    return SourceStrategyMutationPlan(code, "planned" if allowed else "blocked", source_mistake_actions(code), allowed, notes)

