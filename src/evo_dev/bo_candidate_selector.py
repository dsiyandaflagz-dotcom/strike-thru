from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

from .optimizer_modes import BOReadiness, EVO_DEV_DELAYED_BO, should_use_bo
from .validity_engine import validate_candidate


@dataclass(frozen=True)
class BOAcquisitionTrace:
    expected_improvement: float
    uncertainty: float
    niche_score: float
    niche_undercoverage_bonus: float
    mistake_relevance: float
    cost_penalty: float
    complexity_penalty: float
    acquisition_score: float

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class BORankedCandidate:
    candidate_id: str
    candidate: dict[str, Any]
    predicted_score: float
    trace: BOAcquisitionTrace
    selected_for_real_evaluation: bool = False
    selection_source: str = "bo"
    selection_reason: str = "delayed_bo_ranked_valid_candidate_pool"

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "candidate": self.candidate,
            "predicted_score": self.predicted_score,
            "predicted_uncertainty": self.trace.uncertainty,
            "acquisition_score": self.trace.acquisition_score,
            "trace": self.trace.to_dict(),
            "selected_for_real_evaluation": self.selected_for_real_evaluation,
            "selection_source": self.selection_source,
            "selection_reason": self.selection_reason,
        }


def bo_readiness(
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
    stagnation_state: Mapping[str, Any] | None,
) -> BOReadiness:
    mode = str((config or {}).get("default_optimizer", EVO_DEV_DELAYED_BO))
    return should_use_bo(mode, history, config, stagnation_state)


def rank_candidates_with_trace(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
) -> list[BORankedCandidate]:
    """Rank only valid Evo-Dev candidates; never evaluate or promote them."""
    valid_candidates = [_valid_candidate_or_none(candidate) for candidate in candidates]
    valid_candidates = [candidate for candidate in valid_candidates if candidate is not None]
    if not valid_candidates:
        return []

    cfg = config or {}
    baseline = _baseline_score(history)
    uncertainty_weight = float(cfg.get("bo_uncertainty_weight", 0.35) or 0.35)
    improvement_weight = float(cfg.get("bo_expected_improvement_weight", 0.50) or 0.50)
    niche_weight = float(cfg.get("bo_niche_value_weight", 0.10) or 0.10)
    complexity_weight = float(cfg.get("bo_complexity_penalty_weight", 0.05) or 0.05)
    cost_weight = float(cfg.get("bo_cost_penalty_weight", 0.05) or 0.05)
    mistake_weight = float(cfg.get("bo_mistake_relevance_weight", 0.10) or 0.10)

    ranked: list[BORankedCandidate] = []
    for index, candidate in enumerate(valid_candidates):
        predicted_score = float(candidate.get("predicted_score", candidate.get("fitness_score", baseline)) or baseline)
        expected_improvement = max(0.0, baseline - predicted_score)
        uncertainty = float(candidate.get("predicted_uncertainty", _uncertainty(history, index)) or 0.0)
        niche_score = float(candidate.get("niche_score", candidate.get("novelty_score", 0.0)) or 0.0)
        niche_undercoverage_bonus = float(candidate.get("niche_undercoverage_bonus", candidate.get("archive_undercoverage", 0.0)) or 0.0)
        mistake_relevance = float(candidate.get("mistake_relevance", 0.0) or 0.0)
        cost_penalty = float(candidate.get("cost", 1.0) or 1.0) * cost_weight
        complexity_penalty = float(candidate.get("complexity_penalty", 0.0) or 0.0)
        acquisition_score = (
            improvement_weight * expected_improvement
            + uncertainty_weight * uncertainty
            + niche_weight * niche_score
            + niche_weight * niche_undercoverage_bonus
            + mistake_weight * mistake_relevance
            - cost_penalty
            - complexity_weight * complexity_penalty
        )
        trace = BOAcquisitionTrace(
            expected_improvement=float(expected_improvement),
            uncertainty=float(uncertainty),
            niche_score=float(niche_score),
            niche_undercoverage_bonus=float(niche_undercoverage_bonus),
            mistake_relevance=float(mistake_relevance),
            cost_penalty=float(cost_penalty),
            complexity_penalty=float(complexity_penalty),
            acquisition_score=float(acquisition_score),
        )
        ranked.append(BORankedCandidate(
            candidate_id=str(candidate.get("candidate_id", candidate.get("candidate_name", f"candidate_{index}"))),
            candidate=dict(candidate),
            predicted_score=predicted_score,
            trace=trace,
            selected_for_real_evaluation=False,
        ))

    ranked.sort(key=lambda candidate: candidate.trace.acquisition_score, reverse=True)
    if ranked:
        first = ranked[0]
        ranked[0] = BORankedCandidate(
            candidate_id=first.candidate_id,
            candidate=first.candidate,
            predicted_score=first.predicted_score,
            trace=first.trace,
            selected_for_real_evaluation=True,
        )
    return ranked


def select_candidate_for_evaluation(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    rankings = rank_candidates_with_trace(candidates, history, config)
    return rankings[0].to_dict() if rankings else None


def _valid_candidate_or_none(candidate: Mapping[str, Any]) -> dict[str, Any] | None:
    payload = dict(candidate)
    if payload.get("checked_split") == "locked_final_test_set":
        return None
    if not payload.get("protected_hub_checks_passed", False):
        return None
    if not payload.get("validity_first_checks_passed", False):
        return None
    payload.setdefault("selection_source", "bo")
    payload.setdefault("checked_split", "evolution_validation_set")
    report = validate_candidate(payload)
    if not report.valid:
        return None
    return payload


def _baseline_score(history: Mapping[str, Any] | list[Mapping[str, Any]] | None) -> float:
    if isinstance(history, Mapping):
        return float(history.get("champion_score", history.get("baseline_score", 1.0)) or 1.0)
    if history:
        scores = [float(row.get("real_validation_score", row.get("predicted_score", 1.0)) or 1.0) for row in history]
        return min(scores) if scores else 1.0
    return 1.0


def _uncertainty(history: Mapping[str, Any] | list[Mapping[str, Any]] | None, index: int) -> float:
    valid_count = 0
    if isinstance(history, Mapping):
        valid_count = int(history.get("valid_evaluations", 0) or 0)
    elif history:
        valid_count = len(history)
    return max(0.02, 0.25 - 0.002 * valid_count + 0.001 * index)
