from src.evo_dev.bo_selector import rank_valid_candidates
from src.evo_dev.validity_engine import validate_candidate


def _candidate(**overrides):
    payload = {
        "candidate_id": "candidate_valid",
        "fitness_score": 0.68,
        "complexity_penalty": 0.02,
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
    }
    payload.update(overrides)
    return payload


def test_bo_receives_only_valid_candidates() -> None:
    rankings = rank_valid_candidates(
        [
            _candidate(candidate_id="valid_one", fitness_score=0.68),
            _candidate(candidate_id="invalid_one", protected_hub_checks_passed=False),
            _candidate(candidate_id="invalid_two", validity_first_checks_passed=False),
        ],
        {"valid_evaluations": 50, "champion_score": 0.70},
        {},
    )

    assert [ranking.candidate_id for ranking in rankings] == ["valid_one"]
    assert rankings[0].selected_for_real_evaluation is True


def test_invalid_candidates_are_rejected_before_bo_ranking() -> None:
    rankings = rank_valid_candidates(
        [_candidate(uses_future_data=True)],
        {"valid_evaluations": 50},
        {},
    )

    assert rankings == []


def test_bo_cannot_use_locked_final_test() -> None:
    report = validate_candidate({
        "selection_source": "bo",
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
        "checked_split": "locked_final_test_set",
    })

    assert report.valid is False
    assert any("locked final test" in reason for reason in report.reasons)


def test_bo_cannot_promote_directly_or_replace_gates() -> None:
    report = validate_candidate({
        "selection_source": "bo",
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
        "bo_attempts_direct_promotion": True,
        "bo_replaces_promotion_gates": True,
    })

    assert report.valid is False
    assert any("promote" in reason for reason in report.reasons)
    assert any("promotion gates" in reason for reason in report.reasons)
