from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

from .optimizer_modes import BOReadiness, EVO_DEV_DELAYED_BO, should_use_bo
from .validity_engine import validate_candidate


@dataclass(frozen=True)
class CandidateRanking:
    candidate_id: str
    candidate: dict[str, Any]
    predicted_score: float
    predicted_uncertainty: float
    acquisition_score: float
    selected_for_real_evaluation: bool
    selection_source: str
    selection_reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def is_bo_ready(
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
    stagnation_state: Mapping[str, Any] | None,
) -> BOReadiness:
    mode = str((config or {}).get("default_optimizer", EVO_DEV_DELAYED_BO))
    return should_use_bo(mode, history, config, stagnation_state)


def rank_valid_candidates(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
) -> list[CandidateRanking]:
    """Rank already generated, already valid candidates without evaluating them."""
    valid_candidates = [_coerce_valid_candidate(candidate) for candidate in candidates]
    valid_candidates = [candidate for candidate in valid_candidates if candidate is not None]
    if not valid_candidates:
        return []

    uncertainty_weight = float((config or {}).get("bo_uncertainty_weight", 0.35) or 0.35)
    improvement_weight = float((config or {}).get("bo_expected_improvement_weight", 0.50) or 0.50)
    complexity_weight = float((config or {}).get("bo_complexity_penalty_weight", 0.05) or 0.05)
    baseline = _history_baseline(history)
    rankings: list[CandidateRanking] = []

    for index, candidate in enumerate(valid_candidates):
        predicted_score = float(candidate.get("fitness_score", candidate.get("predicted_score", baseline)))
        uncertainty = float(candidate.get("predicted_uncertainty", _fallback_uncertainty(history, index)))
        complexity_penalty = float(candidate.get("complexity_penalty", 0.0) or 0.0)
        expected_improvement = max(0.0, baseline - predicted_score)
        acquisition_score = (
            improvement_weight * expected_improvement
            + uncertainty_weight * uncertainty
            - complexity_weight * complexity_penalty
        )
        rankings.append(CandidateRanking(
            candidate_id=str(candidate.get("candidate_id", candidate.get("candidate_name", f"candidate_{index}"))),
            candidate=candidate,
            predicted_score=predicted_score,
            predicted_uncertainty=uncertainty,
            acquisition_score=float(acquisition_score),
            selected_for_real_evaluation=False,
            selection_source="bo",
            selection_reason="ranked_valid_candidates_only",
        ))

    rankings.sort(key=lambda row: row.acquisition_score, reverse=True)
    if rankings:
        selected = rankings[0]
        rankings[0] = CandidateRanking(
            candidate_id=selected.candidate_id,
            candidate=selected.candidate,
            predicted_score=selected.predicted_score,
            predicted_uncertainty=selected.predicted_uncertainty,
            acquisition_score=selected.acquisition_score,
            selected_for_real_evaluation=True,
            selection_source=selected.selection_source,
            selection_reason=selected.selection_reason,
        )
    return rankings


def select_candidate(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    readiness = is_bo_ready(history, config, (config or {}).get("stagnation_state", {}))
    if not readiness.ready:
        return _fallback_select(candidates, readiness.reason)
    rankings = rank_valid_candidates(candidates, history, config)
    if not rankings:
        return _fallback_select(candidates, "bo_has_no_valid_candidates")
    selected = rankings[0].to_dict()
    selected["bo_readiness_reason"] = readiness.reason
    return selected


def _coerce_valid_candidate(candidate: Mapping[str, Any]) -> dict[str, Any] | None:
    payload = dict(candidate)
    if not payload.get("protected_hub_checks_passed", False):
        return None
    if not payload.get("validity_first_checks_passed", False):
        return None
    payload.setdefault("selection_source", "bo")
    report = validate_candidate(payload)
    if not report.valid:
        return None
    return payload


def _fallback_select(candidates: Sequence[Mapping[str, Any]], reason: str) -> dict[str, Any] | None:
    for candidate in candidates:
        if candidate.get("protected_hub_checks_passed", False) and candidate.get("validity_first_checks_passed", False):
            return {
                "candidate_id": str(candidate.get("candidate_id", candidate.get("candidate_name", "candidate_0"))),
                "candidate": dict(candidate),
                "selected_for_real_evaluation": True,
                "selection_source": "evo_dev_no_bo",
                "selection_reason": f"fallback_to_evo_dev_no_bo:{reason}",
            }
    return None


def _history_baseline(history: Mapping[str, Any] | list[Mapping[str, Any]] | None) -> float:
    if isinstance(history, Mapping):
        return float(history.get("champion_score", history.get("baseline_score", 1.0)) or 1.0)
    if history:
        scores = [float(row.get("real_validation_score", row.get("predicted_score", 1.0)) or 1.0) for row in history]
        return min(scores) if scores else 1.0
    return 1.0


def _fallback_uncertainty(history: Mapping[str, Any] | list[Mapping[str, Any]] | None, index: int) -> float:
    valid_count = 0
    if isinstance(history, Mapping):
        valid_count = int(history.get("valid_evaluations", 0) or 0)
    elif history:
        valid_count = len(history)
    return max(0.01, 0.20 - 0.002 * valid_count + 0.001 * index)
