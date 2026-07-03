import json
import subprocess
import sys

from src.evo_dev.candidate_pool import generate_candidate_pool, valid_pool_as_dicts
from src.evo_dev.hybrid_evo_bo_selector import select_candidates


def _pool():
    return valid_pool_as_dicts(generate_candidate_pool(
        population_size=4,
        error_profile={"mistake_codes": ["UNDERPREDICTED_DRAW", "OVERCONFIDENT_FAVOURITE"]},
        archive_gaps=["draw_failures", "manager_changes"],
    ))


def test_hybrid_selector_uses_evo_dev_fallback_before_bo_ready() -> None:
    result = select_candidates(
        _pool(),
        {"valid_evaluations": 2, "champion_score": 0.70},
        {"default_optimizer": "evo_dev_delayed_bo", "bo_activation_valid_evaluations": 50},
        {"champion_stagnation_generations": 0},
    )

    assert result.selection_source == "evo_dev_no_bo"
    assert result.fallback_reason == "bo_activation_thresholds_not_met"
    assert result.selected_candidates[0]["selection_source"] == "evo_dev_no_bo"


def test_hybrid_selector_uses_bo_after_readiness_and_diagnostics() -> None:
    result = select_candidates(
        _pool(),
        {"valid_evaluations": 50, "champion_score": 0.70},
        {"default_optimizer": "evo_dev_delayed_bo", "bo_activation_valid_evaluations": 50},
        {"champion_stagnation_generations": 0},
    )

    assert result.selection_source == "bo"
    assert result.bo_activation_state["ready"] is True
    assert result.bo_acquisition_trace
    assert result.selected_candidates[0]["trace"]["acquisition_score"] == result.bo_acquisition_trace[0]["acquisition_score"]


def test_hybrid_selector_falls_back_when_bo_unhealthy() -> None:
    result = select_candidates(
        _pool(),
        {"valid_evaluations": 50, "champion_score": 0.70},
        {
            "default_optimizer": "evo_dev_delayed_bo",
            "bo_activation_valid_evaluations": 50,
            "bo_selector_healthy": False,
        },
        {"champion_stagnation_generations": 0},
    )

    assert result.selection_source == "evo_dev_no_bo"
    assert "bo_selector_unhealthy" in result.fallback_reason


def test_evolutionary_executive_hybrid_dry_run_cli_works(tmp_path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.evo_dev.evolutionary_executive",
            "--generations",
            "1",
            "--population-size",
            "3",
            "--selector",
            "hybrid_evo_bo",
            "--optimizer",
            "evo-dev-delayed-bo",
            "--dry-run",
            "--db-path",
            str(tmp_path / "evo_dev.sqlite3"),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)

    assert payload["selector"] == "hybrid_evo_bo"
    assert payload["optimizer"] == "evo_dev_delayed_bo"
    assert payload["generation_summaries"][0]["evaluated_candidates"] >= 1
    assert payload["champion_mutated_during_dry_run"] is False


def test_optimizer_benchmark_cli_imports_and_runs() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.evo_dev.optimizer_benchmark",
            "--optimizers",
            "bo,niche-bo,evo-dev,evo-dev-delayed-bo",
            "--report-by-context",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)

    assert payload["report_by_context"] is True
    assert set(payload["optimizers"]) == {"bo", "niche_bo", "evo_dev_no_bo", "evo_dev_delayed_bo"}
    assert all(result["uses_locked_final_test"] is False for result in payload["results"])
