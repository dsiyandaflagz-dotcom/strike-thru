from src.database.db import read_table
from src.evo_dev.resource_manager import (
    ResourceBudget,
    bo_resource_health,
    decide_candidate_evaluation,
    evaluation_order,
    save_resource_decision,
    should_downshift,
)


def test_cheap_checks_run_before_training_steps() -> None:
    order = evaluation_order()

    assert order.index("protected_hub_checks") < order.index("simple_model_probe")
    assert order.index("validity_first_checks") < order.index("full_candidate_training")


def test_invalid_candidate_rejected_before_training() -> None:
    decision = decide_candidate_evaluation({
        "candidate_id": "bad_candidate",
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": False,
        "expected_improvement": 1.0,
    })

    assert decision.decision == "reject_before_training"
    assert decision.reason == "validity_first_checks_failed"


def test_promising_diverse_or_uncertain_candidate_is_evaluated() -> None:
    decision = decide_candidate_evaluation({
        "candidate_id": "uncertain_candidate",
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
        "uncertainty_score": 0.20,
        "candidate_cost": 2.0,
    })

    assert decision.decision == "evaluate"
    assert decision.fallback_quota_preserved is True


def test_downshift_when_improvement_per_cost_is_poor() -> None:
    decision = should_downshift(
        [
            {"improvement_per_cost": 0.0001, "candidate_cost": 10, "training_time_seconds": 50},
            {"improvement_per_cost": 0.0002, "candidate_cost": 10, "training_time_seconds": 60},
        ],
        ResourceBudget(min_improvement_per_cost=0.001),
    )

    assert decision.decision == "downshift"
    assert decision.bo_weight == 0.25
    assert decision.fallback_quota_preserved is True


def test_bo_resource_health_downweights_stale_or_undertrained_bo() -> None:
    health = bo_resource_health(stale=True, calibrated=False, observation_count=10, min_observations=50)

    assert health["healthy"] is False
    assert health["fallback_to_evo_dev"] is True
    assert health["bo_weight"] == 0.25
    assert "too_few_bo_observations" in health["reasons"]


def test_resource_usage_can_be_stored(tmp_path) -> None:
    db_path = tmp_path / "resource.sqlite3"
    decision = decide_candidate_evaluation({
        "candidate_id": "stored_candidate",
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
        "expected_improvement": 0.02,
        "candidate_cost": 2.0,
    })

    save_resource_decision(str(db_path), "run_1", decision)
    table = read_table(db_path, "evo_dev_resource_usage")

    assert table.loc[0, "candidate_id"] == "stored_candidate"
    assert table.loc[0, "decision"] == "evaluate"
