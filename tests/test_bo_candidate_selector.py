from src.evo_dev.bo_candidate_selector import rank_candidates_with_trace, select_candidate_for_evaluation
from src.evo_dev.candidate_pool import generate_candidate_pool, valid_pool_as_dicts


def _candidate(candidate_id="candidate_a", **overrides):
    candidate = {
        "candidate_id": candidate_id,
        "fitness_score": 0.68,
        "predicted_uncertainty": 0.10,
        "niche_score": 0.20,
        "mistake_relevance": 0.80,
        "cost": 1.0,
        "complexity_penalty": 0.02,
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
    }
    candidate.update(overrides)
    return candidate


def test_bo_candidate_selector_ranks_only_valid_candidates_with_trace() -> None:
    rankings = rank_candidates_with_trace(
        [
            _candidate("valid_candidate", fitness_score=0.67),
            _candidate("invalid_candidate", protected_hub_checks_passed=False),
            _candidate("locked_candidate", checked_split="locked_final_test_set"),
        ],
        {"valid_evaluations": 50, "champion_score": 0.70},
        {},
    )

    assert [ranking.candidate_id for ranking in rankings] == ["valid_candidate"]
    trace = rankings[0].trace.to_dict()
    for key in [
        "expected_improvement",
        "uncertainty",
        "niche_score",
        "mistake_relevance",
        "cost_penalty",
        "complexity_penalty",
        "acquisition_score",
    ]:
        assert key in trace
    assert rankings[0].selected_for_real_evaluation is True


def test_bo_selector_never_evaluates_or_promotes() -> None:
    selected = select_candidate_for_evaluation(
        [_candidate()],
        {"valid_evaluations": 50, "champion_score": 0.70},
        {},
    )

    assert selected["selected_for_real_evaluation"] is True
    assert selected["selection_source"] == "bo"
    assert "promoted" not in selected
    assert "real_validation_score" not in selected


def test_candidate_pool_is_generated_by_evo_dev_before_bo() -> None:
    pool = generate_candidate_pool(
        population_size=3,
        error_profile={"mistake_codes": ["UNDERPREDICTED_DRAW"]},
        archive_gaps=["draw_failures"],
    )
    valid = valid_pool_as_dicts(pool)

    assert len(pool) == 3
    assert len(valid) == 3
    assert all(item.lineage["source"] == "evo_dev_candidate_pool" for item in pool)
    assert all(item.protected_hub_checks_passed for item in pool)
