from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Sequence

from .bo_candidate_selector import bo_readiness, rank_candidates_with_trace
from .optimizer_modes import EVO_DEV_NO_BO


@dataclass(frozen=True)
class HybridSelectionResult:
    selected_candidates: list[dict[str, Any]]
    valid_candidate_count: int
    selection_source: str
    bo_activation_state: dict[str, Any]
    bo_acquisition_trace: list[dict[str, Any]] = field(default_factory=list)
    fallback_reason: str | None = None
    audit_log: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def select_candidates(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
    stagnation_state: Mapping[str, Any] | None = None,
    *,
    batch_size: int = 1,
) -> HybridSelectionResult:
    """Select valid Evo-Dev candidates while preserving Evo-Dev governance."""
    valid_candidates = [
        dict(candidate)
        for candidate in candidates
        if candidate.get("protected_hub_checks_passed", False)
        and candidate.get("validity_first_checks_passed", False)
        and candidate.get("checked_split") != "locked_final_test_set"
    ]
    diagnostics = _diagnostics(config or {})
    readiness = bo_readiness(history, config, stagnation_state)
    bo_state = {
        "ready": readiness.ready,
        "reason": readiness.reason,
        "diagnostics_passed": diagnostics["passed"],
        "diagnostic_reasons": diagnostics["reasons"],
    }

    if not valid_candidates:
        return HybridSelectionResult(
            selected_candidates=[],
            valid_candidate_count=0,
            selection_source=EVO_DEV_NO_BO,
            bo_activation_state=bo_state,
            fallback_reason="no_valid_candidates",
            audit_log=["rejected_invalid_candidates_before_selection"],
        )

    if not readiness.ready or not diagnostics["passed"]:
        selected = _evo_dev_fallback(valid_candidates, batch_size=batch_size)
        return HybridSelectionResult(
            selected_candidates=selected,
            valid_candidate_count=len(valid_candidates),
            selection_source=EVO_DEV_NO_BO,
            bo_activation_state=bo_state,
            fallback_reason=readiness.reason if not readiness.ready else ";".join(diagnostics["reasons"]),
            audit_log=["used_evo_dev_no_bo_bootstrap_or_fallback"],
        )

    ranked = rank_candidates_with_trace(valid_candidates, history, config)
    selected = [ranking.to_dict() for ranking in ranked[: max(1, batch_size)]]
    return HybridSelectionResult(
        selected_candidates=selected,
        valid_candidate_count=len(valid_candidates),
        selection_source="bo",
        bo_activation_state=bo_state,
        bo_acquisition_trace=[ranking.to_dict()["trace"] for ranking in ranked],
        audit_log=["bo_ranked_only_valid_candidates", "evo_dev_retains_promotion_and_audit_control"],
    )


def _diagnostics(config: Mapping[str, Any]) -> dict[str, Any]:
    reasons: list[str] = []
    if config.get("bo_history_stale", False):
        reasons.append("bo_history_stale")
    if config.get("bo_selector_healthy", True) is False:
        reasons.append("bo_selector_unhealthy")
    if config.get("bo_underperforming", False):
        reasons.append("bo_underperforming")
    if config.get("bo_min_training_points"):
        history_points = int(config.get("bo_training_points", config.get("valid_evaluations", 0)) or 0)
        if history_points < int(config["bo_min_training_points"]):
            reasons.append("bo_under_trained")
    return {"passed": not reasons, "reasons": reasons}


def _evo_dev_fallback(candidates: list[dict[str, Any]], *, batch_size: int) -> list[dict[str, Any]]:
    ordered = sorted(
        candidates,
        key=lambda candidate: (
            -float(candidate.get("mistake_relevance", 0.0) or 0.0),
            -float(candidate.get("novelty_score", 0.0) or 0.0),
            float(candidate.get("complexity_penalty", 0.0) or 0.0),
        ),
    )
    selected: list[dict[str, Any]] = []
    for candidate in ordered[: max(1, batch_size)]:
        selected.append({
            "candidate_id": str(candidate.get("candidate_id", candidate.get("candidate_name", "candidate"))),
            "candidate": dict(candidate),
            "selected_for_real_evaluation": True,
            "selection_source": EVO_DEV_NO_BO,
            "selection_reason": "evo_dev_fallback_valid_candidate_selection",
        })
    return selected
