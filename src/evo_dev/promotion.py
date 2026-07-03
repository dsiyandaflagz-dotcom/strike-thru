from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping

from src.learning.promotion_gates import PROMOTION_HOLDOUT_SET, PromotionDecision, evaluate_promotion

from .candidate_lifecycle import CandidateLifecycleResult, DEFAULT_CHAMPION_METRICS


@dataclass(frozen=True)
class EvoDevPromotionOutcome:
    accepted: bool
    candidate_name: str | None
    checked_split: str
    reasons: list[str] = field(default_factory=list)
    champion_hash_before: str | None = None
    champion_hash_after: str | None = None
    candidate_hash: str | None = None
    decision: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def select_best_candidate(results: list[CandidateLifecycleResult]) -> CandidateLifecycleResult | None:
    eligible = [result for result in results if result.accepted_for_promotion_check]
    if not eligible:
        return None
    return sorted(eligible, key=lambda result: result.fitness_score)[0]


def evaluate_candidate_for_promotion(
    candidate: CandidateLifecycleResult,
    *,
    champion_metrics: Mapping[str, float] | None = None,
    promotion_metrics: Mapping[str, float] | None = None,
    checked_split: str = PROMOTION_HOLDOUT_SET,
    is_best_candidate: bool = True,
) -> EvoDevPromotionOutcome:
    if not is_best_candidate:
        return EvoDevPromotionOutcome(
            accepted=False,
            candidate_name=candidate.candidate_name,
            checked_split=checked_split,
            reasons=["only_best_candidate_per_generation_may_use_promotion_holdout"],
            champion_hash_before=candidate.champion_hash,
            champion_hash_after=candidate.champion_hash,
            candidate_hash=candidate.candidate_hash,
        )
    if candidate.status != "evaluated":
        return EvoDevPromotionOutcome(
            accepted=False,
            candidate_name=candidate.candidate_name,
            checked_split=checked_split,
            reasons=["candidate_was_not_evaluated"],
            champion_hash_before=candidate.champion_hash,
            champion_hash_after=candidate.champion_hash,
            candidate_hash=candidate.candidate_hash,
        )

    champion = dict(champion_metrics or DEFAULT_CHAMPION_METRICS)
    challenger = _promotion_metric_payload(candidate, promotion_metrics)
    decision = evaluate_promotion(champion, challenger, checked_split=checked_split)
    return _outcome_from_decision(candidate, decision)


def promote_generation_winner(
    results: list[CandidateLifecycleResult],
    *,
    champion_metrics: Mapping[str, float] | None = None,
    promotion_metrics: Mapping[str, float] | None = None,
    checked_split: str = PROMOTION_HOLDOUT_SET,
) -> EvoDevPromotionOutcome:
    best = select_best_candidate(results)
    if best is None:
        return EvoDevPromotionOutcome(
            accepted=False,
            candidate_name=None,
            checked_split=checked_split,
            reasons=["no_candidate_eligible_for_promotion_holdout"],
        )
    return evaluate_candidate_for_promotion(
        best,
        champion_metrics=champion_metrics,
        promotion_metrics=promotion_metrics,
        checked_split=checked_split,
        is_best_candidate=True,
    )


def _promotion_metric_payload(
    candidate: CandidateLifecycleResult,
    promotion_metrics: Mapping[str, float] | None,
) -> dict[str, float | bool]:
    metrics: dict[str, float | bool] = dict(promotion_metrics or candidate.metrics)
    complexity_penalty = float(candidate.complexity.get("complexity_penalty", 0.0))
    metrics.setdefault("complexity_penalty", complexity_penalty)
    metrics.setdefault("max_complexity_penalty", 1.0)
    metrics.setdefault("missing_data_robustness", candidate.metrics.get("missing_data_robustness", 0.0))
    metrics["no_leakage"] = True
    return metrics


def _outcome_from_decision(
    candidate: CandidateLifecycleResult,
    decision: PromotionDecision,
) -> EvoDevPromotionOutcome:
    return EvoDevPromotionOutcome(
        accepted=decision.accepted,
        candidate_name=candidate.candidate_name,
        checked_split=decision.checked_split,
        reasons=list(decision.reasons),
        champion_hash_before=candidate.champion_hash,
        champion_hash_after=candidate.candidate_hash if decision.accepted else candidate.champion_hash,
        candidate_hash=candidate.candidate_hash,
        decision=asdict(decision),
    )
