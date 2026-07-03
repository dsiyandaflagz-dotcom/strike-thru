from src.evo_dev.novelty import evaluate_novelty_candidate, novelty_is_active


def test_novelty_only_activates_after_stagnation() -> None:
    assert novelty_is_active({"champion_stagnation_generations": 2}) is False
    assert novelty_is_active({"champion_stagnation_generations": 3}) is True


def test_valid_novelty_candidate_can_be_accepted_during_stagnation() -> None:
    decision = evaluate_novelty_candidate(
        {
            "candidate_id": "novel_valid",
            "valid": True,
            "protected_hub_checks_passed": True,
            "leakage_flag": False,
        },
        [0.2, 0.8, 0.4],
        [[0.1, 0.2, 0.3], [0.9, 0.1, 0.3]],
        {"champion_stagnation_generations": 4},
    )

    assert decision.active is True
    assert decision.accepted is True
    assert decision.novelty_score > 0


def test_novelty_rejects_invalid_leaky_or_superficial_candidates() -> None:
    decision = evaluate_novelty_candidate(
        {
            "candidate_id": "bad_novelty",
            "valid": False,
            "protected_hub_checks_passed": False,
            "leakage_flag": True,
            "superficial_change": True,
        },
        [0.1, 0.1],
        [[0.1, 0.1]],
        {"champion_stagnation_generations": 5},
    )

    assert decision.active is True
    assert decision.accepted is False
    assert "invalid_candidate" in decision.warnings
    assert "leakage_flag" in decision.warnings
    assert "superficial_novelty" in decision.warnings
