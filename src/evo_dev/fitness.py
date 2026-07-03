from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class ComplexityInputs:
    active_feature_count: int = 0
    active_advanced_module_count: int = 0
    training_time_seconds: float = 0.0
    high_variance_module_count: int = 0


@dataclass(frozen=True)
class FitnessReport:
    objectives: dict[str, float]
    complexity: dict[str, float | int]
    fitness_score: float
    tradeoffs: list[str]
    accepted_for_ranking: bool
    selection: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


OBJECTIVE_DEFAULTS = {
    "log_loss": 999.0,
    "brier_score": 999.0,
    "calibration_error": 999.0,
    "draw_quality": 0.0,
    "upset_quality": 0.0,
    "expected_goals_error": 999.0,
    "missing_data_robustness": 0.0,
    "competition_robustness": 0.0,
    "manager_change_performance": 0.0,
    "bo_predicted_score": 0.0,
    "bo_uncertainty": 0.0,
    "bo_acquisition_score": 0.0,
    "evaluation_budget_step": 0.0,
    "evaluations_to_threshold": 0.0,
    "quality_gain_over_champion": 0.0,
    "complexity_adjusted_gain": 0.0,
    "source_coverage_score": 0.0,
    "source_reliability_score": 0.0,
    "provenance_completeness_score": 0.0,
    "cache_reproducibility_score": 0.0,
    "fetch_cost_score": 1.0,
    "rate_limit_safety_score": 0.0,
    "manual_only_warning_quality": 0.0,
    "tracking_quality_score": 0.0,
    "live_data_freshness_score": 0.0,
}


def compute_complexity_penalty(inputs: ComplexityInputs | Mapping[str, float | int]) -> float:
    if not isinstance(inputs, ComplexityInputs):
        inputs = ComplexityInputs(
            active_feature_count=int(inputs.get("active_feature_count", 0)),
            active_advanced_module_count=int(inputs.get("active_advanced_module_count", 0)),
            training_time_seconds=float(inputs.get("training_time_seconds", 0.0)),
            high_variance_module_count=int(inputs.get("high_variance_module_count", 0)),
        )
    return (
        0.001 * inputs.active_feature_count
        + 0.010 * inputs.active_advanced_module_count
        + 0.0005 * inputs.training_time_seconds
        + 0.020 * inputs.high_variance_module_count
    )


def _objective(metrics: Mapping[str, float], key: str) -> float:
    try:
        return float(metrics.get(key, OBJECTIVE_DEFAULTS[key]))
    except (TypeError, ValueError):
        return OBJECTIVE_DEFAULTS[key]


def build_fitness_report(
    metrics: Mapping[str, float],
    complexity_inputs: ComplexityInputs | Mapping[str, float | int],
    *,
    baseline_metrics: Mapping[str, float] | None = None,
    selection_metadata: Mapping[str, Any] | None = None,
) -> FitnessReport:
    complexity_penalty = compute_complexity_penalty(complexity_inputs)
    objectives = {
        "log_loss": _objective(metrics, "log_loss"),
        "brier_score": _objective(metrics, "brier_score"),
        "calibration_error": _objective(metrics, "calibration_error"),
        "draw_quality": _objective(metrics, "draw_quality"),
        "upset_quality": _objective(metrics, "upset_quality"),
        "expected_goals_error": _objective(metrics, "expected_goals_error"),
        "missing_data_robustness": _objective(metrics, "missing_data_robustness"),
        "competition_robustness": _objective(metrics, "competition_robustness"),
        "manager_change_performance": _objective(metrics, "manager_change_performance"),
        "bo_predicted_score": _objective(metrics, "bo_predicted_score"),
        "bo_uncertainty": _objective(metrics, "bo_uncertainty"),
        "bo_acquisition_score": _objective(metrics, "bo_acquisition_score"),
        "evaluation_budget_step": _objective(metrics, "evaluation_budget_step"),
        "evaluations_to_threshold": _objective(metrics, "evaluations_to_threshold"),
        "quality_gain_over_champion": _objective(metrics, "quality_gain_over_champion"),
        "complexity_adjusted_gain": _objective(metrics, "complexity_adjusted_gain"),
        "source_coverage_score": _objective(metrics, "source_coverage_score"),
        "source_reliability_score": _objective(metrics, "source_reliability_score"),
        "provenance_completeness_score": _objective(metrics, "provenance_completeness_score"),
        "cache_reproducibility_score": _objective(metrics, "cache_reproducibility_score"),
        "fetch_cost_score": _objective(metrics, "fetch_cost_score"),
        "rate_limit_safety_score": _objective(metrics, "rate_limit_safety_score"),
        "manual_only_warning_quality": _objective(metrics, "manual_only_warning_quality"),
        "tracking_quality_score": _objective(metrics, "tracking_quality_score"),
        "live_data_freshness_score": _objective(metrics, "live_data_freshness_score"),
        "complexity_penalty": complexity_penalty,
    }
    calibration_penalty = objectives["calibration_error"]
    draw_penalty = max(0.0, 1.0 - objectives["draw_quality"])
    missing_data_penalty = max(0.0, 1.0 - objectives["missing_data_robustness"])
    fitness_score = (
        objectives["log_loss"]
        + 0.50 * objectives["brier_score"]
        + calibration_penalty
        + draw_penalty
        + missing_data_penalty
        + complexity_penalty
    )
    tradeoffs = _tradeoffs(objectives, baseline_metrics or {})
    accepted_for_ranking = not any("large complexity increase" in tradeoff for tradeoff in tradeoffs)
    return FitnessReport(
        objectives=objectives,
        complexity={
            **(asdict(complexity_inputs) if isinstance(complexity_inputs, ComplexityInputs) else dict(complexity_inputs)),
            "complexity_penalty": complexity_penalty,
        },
        fitness_score=float(fitness_score),
        tradeoffs=tradeoffs,
        accepted_for_ranking=accepted_for_ranking,
        selection=_selection_report(metrics, selection_metadata or {}),
    )


def _tradeoffs(objectives: Mapping[str, float], baseline_metrics: Mapping[str, float]) -> list[str]:
    tradeoffs: list[str] = []
    if not baseline_metrics:
        return tradeoffs
    baseline_log_loss = float(baseline_metrics.get("log_loss", objectives["log_loss"]))
    baseline_complexity = float(baseline_metrics.get("complexity_penalty", 0.0))
    log_loss_gain = baseline_log_loss - objectives["log_loss"]
    complexity_increase = objectives["complexity_penalty"] - baseline_complexity
    if log_loss_gain > 0 and log_loss_gain < 0.005 and complexity_increase > 0.05:
        tradeoffs.append("Reject tiny log-loss gain with large complexity increase.")
    if objectives["draw_quality"] < float(baseline_metrics.get("draw_quality", 0.0)):
        tradeoffs.append("Draw quality worsened.")
    if objectives["missing_data_robustness"] < float(baseline_metrics.get("missing_data_robustness", 0.0)):
        tradeoffs.append("Missing-data robustness worsened.")
    return tradeoffs


def _selection_report(metrics: Mapping[str, Any], metadata: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "bo_predicted_score": metrics.get("bo_predicted_score"),
        "bo_uncertainty": metrics.get("bo_uncertainty"),
        "bo_acquisition_score": metrics.get("bo_acquisition_score"),
        "bo_selection_source": metadata.get("bo_selection_source", metrics.get("bo_selection_source", "evo_dev_no_bo")),
        "optimizer_mode": metadata.get("optimizer_mode", metrics.get("optimizer_mode", "evo_dev_delayed_bo")),
        "selection_reason": metadata.get("selection_reason", metrics.get("selection_reason", "validity_first_selection")),
        "evaluation_budget_step": metrics.get("evaluation_budget_step"),
        "evaluations_to_threshold": metrics.get("evaluations_to_threshold"),
        "quality_gain_over_champion": metrics.get("quality_gain_over_champion"),
        "complexity_adjusted_gain": metrics.get("complexity_adjusted_gain"),
    }


def rank_fitness_reports(reports: list[FitnessReport]) -> list[FitnessReport]:
    return sorted(reports, key=lambda report: (not report.accepted_for_ranking, report.fitness_score))
