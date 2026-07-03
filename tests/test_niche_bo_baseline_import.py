import pytest

from src.evo_dev.niche_bo import rank_candidates_by_niche, select_per_niche
from src.evo_dev.optimizer_modes import NICHE_BO, validate_optimizer_mode


def _candidate(candidate_id, niche, score):
    return {
        "candidate_id": candidate_id,
        "niche": niche,
        "fitness_score": score,
        "complexity_penalty": 0.01,
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
    }


def test_niche_bo_imports_and_is_benchmark_mode() -> None:
    assert validate_optimizer_mode(NICHE_BO) == NICHE_BO

    results = rank_candidates_by_niche(
        [_candidate("a", "draw_failures", 0.68), _candidate("b", "manager_changes", 0.69)],
        {"valid_evaluations": 50, "champion_score": 0.70},
        {},
    )

    assert {result.niche_key for result in results} == {"draw_failures", "manager_changes"}
    assert all(result.benchmark_backup_only is True for result in results)
    assert all(result.replaces_map_elites is False for result in results)


def test_niche_bo_selects_one_candidate_per_niche() -> None:
    selections = select_per_niche(
        [
            _candidate("a", "draw_failures", 0.68),
            _candidate("b", "draw_failures", 0.69),
            _candidate("c", "manager_changes", 0.67),
        ],
        {"valid_evaluations": 50, "champion_score": 0.70},
        {},
    )

    assert len(selections) == 2
    assert all(selection["selection_source"] == "bo" for selection in selections)


def test_niche_bo_does_not_replace_map_elites_by_default() -> None:
    with pytest.raises(ValueError, match="may not replace MAP-Elites"):
        rank_candidates_by_niche(
            [_candidate("a", "draw_failures", 0.68)],
            {"valid_evaluations": 50},
            {"replace_map_elites": True},
        )
