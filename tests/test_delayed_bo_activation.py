from src.evo_dev.bo_selector import is_bo_ready, select_candidate
from src.evo_dev.optimizer_modes import EVO_DEV_DELAYED_BO, should_use_bo


def _config(**overrides):
    config = {
        "default_optimizer": EVO_DEV_DELAYED_BO,
        "bo_activation_valid_evaluations": 50,
        "bo_activation_generations": 5,
        "bo_activation_stagnation_generations": 3,
        "bo_fallback_to_evo_dev": True,
    }
    config.update(overrides)
    return config


def _valid_candidate(candidate_id="candidate_a"):
    return {
        "candidate_id": candidate_id,
        "fitness_score": 0.68,
        "complexity_penalty": 0.02,
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
    }


def test_bo_inactive_before_activation_triggers() -> None:
    readiness = should_use_bo(
        EVO_DEV_DELAYED_BO,
        {"valid_evaluations": 10},
        _config(generations_completed=2),
        {"champion_stagnation_generations": 1},
    )

    assert readiness.ready is False
    assert readiness.reason == "bo_activation_thresholds_not_met"


def test_bo_activates_after_valid_evaluations_threshold() -> None:
    readiness = is_bo_ready(
        {"valid_evaluations": 50},
        _config(),
        {"champion_stagnation_generations": 0},
    )

    assert readiness.ready is True
    assert readiness.reason == "valid_evaluations_threshold_reached"


def test_bo_activates_after_generations_threshold() -> None:
    readiness = should_use_bo(
        EVO_DEV_DELAYED_BO,
        {"valid_evaluations": 4},
        _config(generations_completed=5),
        {"champion_stagnation_generations": 0},
    )

    assert readiness.ready is True
    assert readiness.reason == "generations_completed_threshold_reached"


def test_bo_activates_after_champion_stagnation_threshold() -> None:
    readiness = should_use_bo(
        EVO_DEV_DELAYED_BO,
        {"valid_evaluations": 4},
        _config(generations_completed=1),
        {"champion_stagnation_generations": 3},
    )

    assert readiness.ready is True
    assert readiness.reason == "champion_stagnation_threshold_reached"


def test_evo_dev_fallback_when_bo_not_ready() -> None:
    selected = select_candidate(
        [_valid_candidate()],
        {"valid_evaluations": 3},
        _config(generations_completed=1, stagnation_state={"champion_stagnation_generations": 0}),
    )

    assert selected["selection_source"] == "evo_dev_no_bo"
    assert "fallback_to_evo_dev_no_bo" in selected["selection_reason"]
