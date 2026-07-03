from src.evo_dev.age_layers import (
    assign_age_layer,
    evaluate_age_layer_candidate,
    filter_retirable_candidates,
)


def test_age_layer_assignment() -> None:
    assert assign_age_layer(1) == "young"
    assert assign_age_layer(10) == "mature"
    assert assign_age_layer(25) == "senior"


def test_young_candidate_gets_grace_period() -> None:
    decision = evaluate_age_layer_candidate(
        {
            "candidate_id": "young_candidate",
            "created_generation": 9,
            "valid": True,
            "fitness_delta": -0.10,
        },
        current_generation=10,
        weak_candidate_threshold=0.0,
    )

    assert decision.youth_protected is True
    assert decision.can_retire is False
    assert decision.reason == "young_candidate_in_grace_period"


def test_old_champion_remains_protected() -> None:
    decision = evaluate_age_layer_candidate(
        {
            "candidate_id": "champion",
            "created_generation": 0,
            "is_champion": True,
            "valid": True,
            "fitness_delta": -1.0,
        },
        current_generation=100,
    )

    assert decision.champion_protected is True
    assert decision.can_retire is False
    assert decision.reason == "old_champion_remains_protected"


def test_weak_young_candidate_retires_after_grace_period() -> None:
    decision = evaluate_age_layer_candidate(
        {
            "candidate_id": "weak_young",
            "created_generation": 1,
            "valid": True,
            "fitness_delta": -0.20,
        },
        current_generation=5,
        weak_candidate_threshold=0.0,
    )

    assert decision.layer == "young"
    assert decision.youth_protected is False
    assert decision.can_retire is True


def test_filter_retirable_candidates_does_not_delete_young_grace_or_champion() -> None:
    retired = filter_retirable_candidates(
        [
            {"candidate_id": "young", "created_generation": 9, "valid": True, "fitness_delta": -0.5},
            {"candidate_id": "champion", "created_generation": 0, "is_champion": True, "valid": True},
            {"candidate_id": "invalid", "created_generation": 0, "valid": False},
        ],
        current_generation=10,
    )

    assert retired == ["invalid"]
