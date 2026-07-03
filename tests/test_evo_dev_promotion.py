import pytest

from src.evo_dev.candidate_lifecycle import run_candidate_lifecycle
from src.evo_dev.promotion import evaluate_candidate_for_promotion, promote_generation_winner, select_best_candidate
from src.learning.promotion_gates import LOCKED_FINAL_TEST_SET


def test_best_candidate_can_be_promoted_without_mutating_champion() -> None:
    champion_metrics = {
        "log_loss": 0.70,
        "brier_score": 0.22,
        "calibration_error": 0.05,
        "draw_quality": 0.40,
        "missing_data_robustness": 0.85,
    }
    weak = run_candidate_lifecycle(
        candidate_name="weak_candidate",
        mutation_targets=["elo_k_factor"],
        metrics_override={
            "log_loss": 0.699,
            "brier_score": 0.22,
            "calibration_error": 0.05,
            "draw_quality": 0.40,
            "upset_quality": 0.45,
            "expected_goals_error": 0.90,
            "missing_data_robustness": 0.85,
            "competition_robustness": 0.80,
            "manager_change_performance": 0.40,
        },
    )
    strong = run_candidate_lifecycle(
        candidate_name="strong_candidate",
        mutation_targets=["draw_correction"],
        metrics_override={
            "log_loss": 0.68,
            "brier_score": 0.21,
            "calibration_error": 0.06,
            "draw_quality": 0.42,
            "upset_quality": 0.46,
            "expected_goals_error": 0.88,
            "missing_data_robustness": 0.90,
            "competition_robustness": 0.82,
            "manager_change_performance": 0.42,
        },
    )

    best = select_best_candidate([weak, strong])
    outcome = promote_generation_winner([weak, strong], champion_metrics=champion_metrics)

    assert best.candidate_name == "strong_candidate"
    assert outcome.accepted is True
    assert outcome.candidate_name == "strong_candidate"
    assert outcome.champion_hash_before == strong.champion_hash
    assert outcome.champion_hash_after == strong.candidate_hash


def test_worse_candidate_is_rejected_by_promotion_gate() -> None:
    candidate = run_candidate_lifecycle(
        candidate_name="worse_candidate",
        mutation_targets=["elo_k_factor"],
        metrics_override={
            "log_loss": 0.72,
            "brier_score": 0.23,
            "calibration_error": 0.05,
            "draw_quality": 0.35,
            "upset_quality": 0.45,
            "expected_goals_error": 0.90,
            "missing_data_robustness": 0.85,
            "competition_robustness": 0.80,
            "manager_change_performance": 0.40,
        },
    )

    outcome = evaluate_candidate_for_promotion(candidate)

    assert outcome.accepted is False
    assert "log_loss_improvement_below_1_percent" in outcome.reasons
    assert outcome.champion_hash_after == candidate.champion_hash


def test_only_best_candidate_may_use_promotion_holdout() -> None:
    candidate = run_candidate_lifecycle(
        candidate_name="non_best_candidate",
        mutation_targets=["elo_k_factor"],
    )

    outcome = evaluate_candidate_for_promotion(candidate, is_best_candidate=False)

    assert outcome.accepted is False
    assert outcome.reasons == ["only_best_candidate_per_generation_may_use_promotion_holdout"]


def test_locked_final_test_cannot_be_used_by_evo_dev_promotion() -> None:
    candidate = run_candidate_lifecycle(
        candidate_name="candidate_locked_test_attempt",
        mutation_targets=["elo_k_factor"],
    )

    with pytest.raises(ValueError, match="final audit only"):
        evaluate_candidate_for_promotion(candidate, checked_split=LOCKED_FINAL_TEST_SET)
