from src.evo_dev.fitness import (
    ComplexityInputs,
    build_fitness_report,
    compute_complexity_penalty,
    rank_fitness_reports,
)


def _metrics() -> dict[str, float]:
    return {
        "log_loss": 0.70,
        "brier_score": 0.20,
        "calibration_error": 0.03,
        "draw_quality": 0.60,
        "upset_quality": 0.55,
        "expected_goals_error": 0.80,
        "missing_data_robustness": 0.90,
        "competition_robustness": 0.85,
        "manager_change_performance": 0.50,
    }


def test_complexity_penalty_formula() -> None:
    penalty = compute_complexity_penalty(ComplexityInputs(
        active_feature_count=30,
        active_advanced_module_count=2,
        training_time_seconds=100,
        high_variance_module_count=1,
    ))

    assert penalty == 0.001 * 30 + 0.010 * 2 + 0.0005 * 100 + 0.020 * 1


def test_fitness_report_tracks_all_objectives_separately() -> None:
    report = build_fitness_report(_metrics(), {
        "active_feature_count": 20,
        "active_advanced_module_count": 0,
        "training_time_seconds": 10,
        "high_variance_module_count": 0,
    })

    for key in [
        "log_loss",
        "brier_score",
        "calibration_error",
        "draw_quality",
        "upset_quality",
        "expected_goals_error",
        "missing_data_robustness",
        "competition_robustness",
        "manager_change_performance",
        "complexity_penalty",
    ]:
        assert key in report.objectives

    expected = (
        0.70
        + 0.50 * 0.20
        + 0.03
        + (1.0 - 0.60)
        + (1.0 - 0.90)
        + report.objectives["complexity_penalty"]
    )
    assert report.fitness_score == expected


def test_tiny_gain_large_complexity_increase_is_rejected_for_ranking() -> None:
    metrics = _metrics()
    metrics["log_loss"] = 0.699
    report = build_fitness_report(
        metrics,
        ComplexityInputs(
            active_feature_count=100,
            active_advanced_module_count=4,
            training_time_seconds=300,
            high_variance_module_count=2,
        ),
        baseline_metrics={
            "log_loss": 0.700,
            "complexity_penalty": 0.01,
            "draw_quality": 0.60,
            "missing_data_robustness": 0.90,
        },
    )

    assert report.accepted_for_ranking is False
    assert any("tiny log-loss gain" in tradeoff for tradeoff in report.tradeoffs)


def test_rank_fitness_reports_orders_by_score_and_rejection() -> None:
    good = build_fitness_report(_metrics(), ComplexityInputs(active_feature_count=10))
    bad_metrics = _metrics()
    bad_metrics["log_loss"] = 1.0
    bad = build_fitness_report(bad_metrics, ComplexityInputs(active_feature_count=10))

    ranked = rank_fitness_reports([bad, good])

    assert ranked[0] == good

