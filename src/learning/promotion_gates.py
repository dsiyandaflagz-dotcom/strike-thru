from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


LOCKED_FINAL_TEST_SET = "locked_final_test_set"
PROMOTION_HOLDOUT_SET = "promotion_holdout_set"


@dataclass(frozen=True)
class PromotionDecision:
    accepted: bool
    reasons: list[str]
    checked_split: str


def _metric(metrics: Mapping[str, float], key: str, default: float) -> float:
    value = metrics.get(key, default)
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def assert_split_allowed_for_promotion(split_name: str) -> None:
    if split_name == LOCKED_FINAL_TEST_SET:
        raise ValueError(
            "locked_final_test_set is final audit only and cannot be used for promotion, tuning, "
            "feature selection, or Evo-Dev mutation."
        )


def evaluate_promotion(
    champion_metrics: Mapping[str, float],
    challenger_metrics: Mapping[str, float],
    *,
    checked_split: str = PROMOTION_HOLDOUT_SET,
    min_log_loss_improvement: float = 0.01,
    max_calibration_worsening: float = 0.02,
) -> PromotionDecision:
    """Evaluate champion/challenger promotion gates without using locked final test."""
    assert_split_allowed_for_promotion(checked_split)
    reasons: list[str] = []

    champion_log_loss = _metric(champion_metrics, "log_loss", float("inf"))
    challenger_log_loss = _metric(challenger_metrics, "log_loss", float("inf"))
    required_log_loss = champion_log_loss * (1.0 - min_log_loss_improvement)
    if challenger_log_loss <= required_log_loss:
        reasons.append("log_loss_improved")
    else:
        reasons.append("log_loss_improvement_below_1_percent")

    champion_brier = _metric(champion_metrics, "brier_score", float("inf"))
    challenger_brier = _metric(challenger_metrics, "brier_score", float("inf"))
    if challenger_brier <= champion_brier:
        reasons.append("brier_score_not_worse")
    else:
        reasons.append("brier_score_worse")

    champion_calibration = _metric(champion_metrics, "calibration_error", float("inf"))
    challenger_calibration = _metric(challenger_metrics, "calibration_error", float("inf"))
    if challenger_calibration <= champion_calibration + max_calibration_worsening:
        reasons.append("calibration_not_worse_beyond_threshold")
    else:
        reasons.append("calibration_worse_beyond_2_percent")

    if _metric(challenger_metrics, "draw_quality", 0.0) >= _metric(champion_metrics, "draw_quality", 0.0):
        reasons.append("draw_quality_not_worse")
    else:
        reasons.append("draw_quality_worse")

    if _metric(challenger_metrics, "missing_data_robustness", _metric(challenger_metrics, "data_coverage", 0.0)) >= 0.70:
        reasons.append("missing_data_robustness_acceptable")
    else:
        reasons.append("missing_data_robustness_unacceptable")

    if bool(challenger_metrics.get("no_leakage", False)):
        reasons.append("no_leakage_passed")
    else:
        reasons.append("no_leakage_failed")

    if _metric(challenger_metrics, "complexity_penalty", 0.0) <= _metric(challenger_metrics, "max_complexity_penalty", 1.0):
        reasons.append("complexity_penalty_acceptable")
    else:
        reasons.append("complexity_penalty_too_high")

    failing_reasons = {
        "log_loss_improvement_below_1_percent",
        "brier_score_worse",
        "calibration_worse_beyond_2_percent",
        "draw_quality_worse",
        "missing_data_robustness_unacceptable",
        "no_leakage_failed",
        "complexity_penalty_too_high",
    }
    failed = [reason for reason in reasons if reason in failing_reasons]
    return PromotionDecision(accepted=not failed, reasons=reasons, checked_split=checked_split)
