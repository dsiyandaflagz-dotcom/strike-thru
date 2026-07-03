import json

import pytest

from src.database.db import read_table
from src.evo_dev.audit_log import (
    REQUIRED_AUDIT_FIELDS,
    build_audit_record_from_lifecycle,
    build_candidate_audit_record,
    save_candidate_audit,
    validate_audit_record,
    write_audit_jsonl,
)
from src.evo_dev.candidate_lifecycle import run_candidate_lifecycle
from src.evo_dev.system_genome import default_system_genome


def _candidate():
    return {
        "candidate_id": "audit_candidate",
        "genome_version": "v1",
        "parent_genome": default_system_genome().to_dict(),
        "mutation_targets": ["elo_k_factor"],
        "random_seed": 42,
        "metrics": {"log_loss": 0.68},
        "complexity": {"complexity_penalty": 0.02},
        "status": "evaluated",
        "protected_hub_checks_passed": True,
        "validity_first_checks_passed": True,
        "selection_source": "bo",
        "optimizer_mode": "evo_dev_delayed_bo",
        "candidate_pool_id": "pool_1",
        "bo_surrogate_version": "surrogate_v1",
        "evals_to_threshold": 12,
        "auc_of_best_fitness": 0.72,
        "trace": {
            "expected_improvement": 0.03,
            "uncertainty": 0.10,
            "niche_undercoverage_bonus": 0.20,
            "mistake_relevance": 0.50,
            "cost_penalty": 0.05,
            "complexity_penalty": 0.02,
            "acquisition_score": 0.12,
        },
    }


def test_candidate_audit_record_contains_required_fields() -> None:
    record = build_candidate_audit_record(_candidate())
    payload = record.to_dict()

    for field_name in REQUIRED_AUDIT_FIELDS:
        assert field_name in payload
    validate_audit_record(record)
    assert record.bo_audit.expected_improvement == 0.03
    assert record.bo_audit.niche_undercoverage_bonus == 0.20
    assert record.bo_audit.selected_by == "bo"


def test_audit_record_validation_rejects_missing_fields() -> None:
    with pytest.raises(ValueError, match="missing required fields"):
        validate_audit_record({"candidate_id": "incomplete"})


def test_lifecycle_result_can_build_candidate_audit() -> None:
    result = run_candidate_lifecycle(candidate_name="audited_lifecycle_candidate")
    record = build_audit_record_from_lifecycle(result)

    validate_audit_record(record)
    assert record.candidate_id == "audited_lifecycle_candidate"
    assert record.metrics["log_loss"] < 0.70


def test_audit_record_can_be_written_to_jsonl_and_database(tmp_path) -> None:
    record = build_candidate_audit_record(_candidate())
    jsonl_path = tmp_path / "audit" / "records.jsonl"
    db_path = tmp_path / "audit.sqlite3"

    write_audit_jsonl(jsonl_path, record)
    save_candidate_audit(str(db_path), "run_1", record)

    line = jsonl_path.read_text(encoding="utf-8").strip()
    assert json.loads(line)["candidate_id"] == "audit_candidate"
    table = read_table(db_path, "evo_dev_candidate_audits")
    assert table.loc[0, "candidate_id"] == "audit_candidate"
