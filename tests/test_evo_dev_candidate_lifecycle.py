import json
import subprocess
import sys

from src.database.db import read_table
from src.evo_dev.candidate_lifecycle import run_candidate_lifecycle
from src.evo_dev.mutation import create_candidate_genome
from src.evo_dev.system_genome import default_system_genome


def test_candidate_lifecycle_evaluates_valid_dry_run_and_stores_metrics(tmp_path) -> None:
    db_path = tmp_path / "evo_dev.sqlite3"

    result = run_candidate_lifecycle(
        candidate_name="candidate_valid",
        mutation_targets=["elo_k_factor"],
        db_path=db_path,
        dry_run=True,
    )

    assert result.status == "evaluated"
    assert result.training_split == "training_set"
    assert result.evaluation_split == "evolution_validation_set"
    assert result.validity_report["valid"] is True
    assert result.metrics["log_loss"] < 0.70
    assert "fitness_score" in result.fitness_report

    stored = read_table(db_path, "evo_dev_candidate_results")
    assert "fitness_score" in set(stored["metric_name"])
    assert set(stored["candidate_name"]) == {"candidate_valid"}


def test_candidate_lifecycle_rejects_protected_hub_before_training(tmp_path) -> None:
    result = run_candidate_lifecycle(
        candidate_name="candidate_bad",
        mutation_targets=["feature_schema"],
        db_path=tmp_path / "evo_dev.sqlite3",
        dry_run=True,
    )

    assert result.status == "rejected"
    assert result.metrics == {}
    assert any("protected hub" in reason for reason in result.validity_report["reasons"])
    assert "rejected_by_protected_hub_checks" in result.audit_log


def test_candidate_lifecycle_rejects_validity_failure() -> None:
    result = run_candidate_lifecycle(
        candidate_name="candidate_future_data",
        mutation_targets=["elo_k_factor"],
        dry_run=True,
        candidate_flags={"uses_future_data": True},
    )

    assert result.status == "rejected"
    assert any("future data" in reason for reason in result.validity_report["reasons"])


def test_candidate_mutation_does_not_mutate_champion_in_place() -> None:
    champion = default_system_genome()
    before_hash = champion.reproducibility_hash()

    mutation = create_candidate_genome(champion, "candidate", ["home_advantage"])

    assert mutation.accepted is True
    assert champion.reproducibility_hash() == before_hash
    assert mutation.genome.reproducibility_hash() != before_hash
    assert mutation.genome.team_elo_settings["home_advantage"] != champion.team_elo_settings["home_advantage"]


def test_evolutionary_executive_dry_run_cli_works(tmp_path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.evo_dev.evolutionary_executive",
            "--generations",
            "1",
            "--population-size",
            "2",
            "--dry-run",
            "--db-path",
            str(tmp_path / "evo_dev.sqlite3"),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)

    assert payload["dry_run"] is True
    assert payload["generations"] == 1
    assert payload["population_size"] == 2
    assert payload["champion_mutated_during_dry_run"] is False
    assert payload["generation_summaries"][0]["candidate_count"] == 2
