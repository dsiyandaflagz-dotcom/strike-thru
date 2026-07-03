from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Mapping

from src.database.db import get_connection
from src.database.schema import create_schema


CHEAP_CHECK_ORDER = (
    "protected_hub_checks",
    "validity_first_checks",
    "leakage_policy_checks",
    "missing_data_policy_checks",
)
TRAINING_ORDER = (
    "simple_model_probe",
    "full_candidate_training",
    "promotion_holdout_check_for_generation_winner_only",
)


@dataclass(frozen=True)
class ResourceBudget:
    max_training_seconds: float = 3600.0
    max_candidate_cost: float = 100.0
    min_improvement_per_cost: float = 0.001
    exploration_quota: float = 0.10
    uncertainty_quota: float = 0.10
    archive_undercoverage_quota: float = 0.10

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class CandidateResourceProfile:
    candidate_id: str
    valid: bool
    protected_hub_checks_passed: bool
    promising_score: float = 0.0
    diversity_score: float = 0.0
    uncertainty_score: float = 0.0
    archive_undercoverage: float = 0.0
    candidate_cost: float = 1.0
    training_time_seconds: float = 0.0
    expected_improvement: float = 0.0

    @property
    def improvement_per_cost(self) -> float:
        return compute_improvement_per_cost(self.expected_improvement, self.candidate_cost)

    def to_dict(self) -> dict[str, float | str | bool]:
        payload = asdict(self)
        payload["improvement_per_cost"] = self.improvement_per_cost
        return payload


@dataclass(frozen=True)
class ResourceDecision:
    candidate_id: str
    decision: str
    reason: str
    evaluation_order: list[str]
    candidate_cost: float
    training_time_seconds: float
    improvement_per_cost: float
    bo_weight: float = 1.0
    fallback_quota_preserved: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TrainingTimer:
    candidate_id: str
    started_at: float = field(default_factory=perf_counter)
    training_time_seconds: float = 0.0

    def stop(self) -> float:
        self.training_time_seconds = perf_counter() - self.started_at
        return self.training_time_seconds


def evaluation_order() -> list[str]:
    """Cheap safety checks always precede model training."""
    return [*CHEAP_CHECK_ORDER, *TRAINING_ORDER]


def profile_from_candidate(candidate: Mapping[str, Any]) -> CandidateResourceProfile:
    trace = candidate.get("trace", {}) or {}
    return CandidateResourceProfile(
        candidate_id=str(candidate.get("candidate_id", candidate.get("candidate_name", "candidate"))),
        valid=bool(candidate.get("valid", candidate.get("validity_first_checks_passed", False))),
        protected_hub_checks_passed=bool(candidate.get("protected_hub_checks_passed", False)),
        promising_score=float(candidate.get("promising_score", candidate.get("fitness_score", 0.0)) or 0.0),
        diversity_score=float(candidate.get("diversity_score", candidate.get("novelty_score", 0.0)) or 0.0),
        uncertainty_score=float(candidate.get("uncertainty_score", trace.get("uncertainty", 0.0)) or 0.0),
        archive_undercoverage=float(candidate.get("archive_undercoverage", trace.get("niche_undercoverage_bonus", 0.0)) or 0.0),
        candidate_cost=float(candidate.get("candidate_cost", candidate.get("cost", 1.0)) or 1.0),
        training_time_seconds=float(candidate.get("training_time_seconds", 0.0) or 0.0),
        expected_improvement=float(candidate.get("expected_improvement", trace.get("expected_improvement", 0.0)) or 0.0),
    )


def decide_candidate_evaluation(
    candidate: Mapping[str, Any] | CandidateResourceProfile,
    budget: ResourceBudget | None = None,
) -> ResourceDecision:
    budget = budget or ResourceBudget()
    profile = candidate if isinstance(candidate, CandidateResourceProfile) else profile_from_candidate(candidate)
    order = evaluation_order()

    if not profile.protected_hub_checks_passed:
        return _decision(profile, "reject_before_training", "protected_hub_checks_failed", order)
    if not profile.valid:
        return _decision(profile, "reject_before_training", "validity_first_checks_failed", order)
    if profile.candidate_cost > budget.max_candidate_cost:
        return _decision(profile, "skip", "candidate_cost_exceeds_budget", order)
    if profile.training_time_seconds > budget.max_training_seconds:
        return _decision(profile, "downshift", "training_time_exceeds_budget", order)

    promising = profile.expected_improvement > 0 or profile.promising_score > 0
    diverse = profile.diversity_score >= budget.exploration_quota
    uncertain = profile.uncertainty_score >= budget.uncertainty_quota
    undercovered = profile.archive_undercoverage >= budget.archive_undercoverage_quota
    if promising or diverse or uncertain or undercovered:
        return _decision(profile, "evaluate", "promising_valid_diverse_uncertain_or_undercovered", order)
    return _decision(profile, "skip", "not_promising_enough_for_expensive_evaluation", order)


def should_downshift(
    recent_resource_records: list[Mapping[str, Any]],
    budget: ResourceBudget | None = None,
) -> ResourceDecision:
    budget = budget or ResourceBudget()
    if not recent_resource_records:
        profile = CandidateResourceProfile("resource_policy", True, True)
        return _decision(profile, "continue", "no_resource_history_yet", evaluation_order())
    average = sum(float(row.get("improvement_per_cost", 0.0) or 0.0) for row in recent_resource_records) / len(recent_resource_records)
    total_time = sum(float(row.get("training_time_seconds", 0.0) or 0.0) for row in recent_resource_records)
    profile = CandidateResourceProfile(
        "resource_policy",
        True,
        True,
        candidate_cost=sum(float(row.get("candidate_cost", 0.0) or 0.0) for row in recent_resource_records),
        training_time_seconds=total_time,
        expected_improvement=average,
    )
    if average < budget.min_improvement_per_cost:
        return ResourceDecision(
            profile.candidate_id,
            "downshift",
            "improvement_per_cost_below_threshold",
            evaluation_order(),
            profile.candidate_cost,
            profile.training_time_seconds,
            average,
            bo_weight=0.25,
            fallback_quota_preserved=True,
        )
    return _decision(profile, "continue", "resource_efficiency_acceptable", evaluation_order())


def bo_resource_health(
    *,
    stale: bool = False,
    calibrated: bool = True,
    observation_count: int = 0,
    min_observations: int = 50,
) -> dict[str, Any]:
    reasons: list[str] = []
    if stale:
        reasons.append("bo_surrogate_stale")
    if not calibrated:
        reasons.append("bo_surrogate_uncalibrated")
    if observation_count < min_observations:
        reasons.append("too_few_bo_observations")
    return {
        "healthy": not reasons,
        "bo_weight": 1.0 if not reasons else 0.25,
        "fallback_to_evo_dev": bool(reasons),
        "exploration_quota_preserved": True,
        "reasons": reasons,
    }


def compute_improvement_per_cost(improvement: float, cost: float) -> float:
    safe_cost = max(float(cost), 1e-9)
    return float(improvement) / safe_cost


def save_resource_decision(db_path: str, run_id: str, decision: ResourceDecision) -> None:
    create_schema(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO evo_dev_resource_usage
                (run_id, candidate_id, training_time_seconds, candidate_cost, improvement_per_cost, decision, reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                decision.candidate_id,
                decision.training_time_seconds,
                decision.candidate_cost,
                decision.improvement_per_cost,
                decision.decision,
                decision.reason,
                now,
            ),
        )
        conn.commit()


def _decision(
    profile: CandidateResourceProfile,
    decision: str,
    reason: str,
    order: list[str],
) -> ResourceDecision:
    return ResourceDecision(
        candidate_id=profile.candidate_id,
        decision=decision,
        reason=reason,
        evaluation_order=order,
        candidate_cost=profile.candidate_cost,
        training_time_seconds=profile.training_time_seconds,
        improvement_per_cost=profile.improvement_per_cost,
    )
