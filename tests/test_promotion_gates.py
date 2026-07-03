import pytest

from src.learning.promotion_gates import (
    LOCKED_FINAL_TEST_SET,
    PROMOTION_HOLDOUT_SET,
    evaluate_promotion,
)


def _champion() -> dict[str, float]:
    return {
        "log_loss": 0.70,
        "brier_score": 0.22,
        "calibration_error": 0.05,
        "draw_quality": 0.40,
        "data_coverage": 0.90,
    }


def _challenger_good() -> dict[str, float]:
    return {
        "log_loss": 0.68,
        "brier_score": 0.21,
        "calibration_error": 0.06,
        "draw_quality": 0.41,
        "data_coverage": 0.90,
        "missing_data_robustness": 0.90,
        "no_leakage": True,
        "complexity_penalty": 0.20,
        "max_complexity_penalty": 1.0,
    }


def test_promotion_gate_accepts_better_challenger() -> None:
    decision = evaluate_promotion(_champion(), _challenger_good(), checked_split=PROMOTION_HOLDOUT_SET)

    assert decision.accepted is True
    assert "log_loss_improved" in decision.reasons
    assert decision.checked_split == PROMOTION_HOLDOUT_SET


def test_promotion_gate_rejects_worse_challenger() -> None:
    challenger = _challenger_good()
    challenger.update({
        "log_loss": 0.71,
        "brier_score": 0.23,
        "draw_quality": 0.35,
    })

    decision = evaluate_promotion(_champion(), challenger)

    assert decision.accepted is False
    assert "log_loss_improvement_below_1_percent" in decision.reasons
    assert "brier_score_worse" in decision.reasons
    assert "draw_quality_worse" in decision.reasons


def test_locked_final_test_cannot_be_used_for_promotion() -> None:
    with pytest.raises(ValueError, match="final audit only"):
        evaluate_promotion(_champion(), _challenger_good(), checked_split=LOCKED_FINAL_TEST_SET)


def test_promotion_gate_rejects_leakage_and_complexity() -> None:
    challenger = _challenger_good()
    challenger.update({
        "no_leakage": False,
        "complexity_penalty": 2.0,
        "max_complexity_penalty": 1.0,
    })

    decision = evaluate_promotion(_champion(), challenger)

    assert decision.accepted is False
    assert "no_leakage_failed" in decision.reasons
    assert "complexity_penalty_too_high" in decision.reasons

