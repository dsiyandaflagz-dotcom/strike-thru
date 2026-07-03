from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping

from src.database.db import get_connection
from src.database.schema import create_schema


REQUIRED_AUDIT_FIELDS = (
    "candidate_id",
    "genome_version",
    "parent_genome",
    "mutation_operators",
    "random_seed",
    "data_split_versions",
    "feature_schema_version",
    "model_version",
    "metrics",
    "complexity",
    "promotion_or_rejection_reason",
    "protected_hub_checks",
    "validity_checks",
)


@dataclass(frozen=True)
class BOAuditFields:
    candidate_pool_id: str | None = None
    bo_surrogate_version: str | None = None
    acquisition_function: str | None = None
    expected_improvement: float | None = None
    uncertainty_estimate: float | None = None
    niche_undercoverage_bonus: float | None = None
    bo_activation_trigger_state: dict[str, Any] = field(default_factory=dict)
    bo_fallback_deactivation_reason: str | None = None
    optimizer_mode_used: str = "evo_dev_delayed_bo"
    evals_to_threshold: int | None = None
    auc_of_best_fitness: float | None = None
    per_context_optimizer_comparison_results: dict[str, Any] = field(default_factory=dict)
    mistake_relevance_bonus: float | None = None
    cost_penalty: float | None = None
    complexity_penalty: float | None = None
    final_acquisition_score: float | None = None
    selected_by: str = "evo_dev_no_bo"
    evaluation_decision_reason: str = "not_recorded"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CandidateAuditRecord:
    candidate_id: str
    genome_version: str
    parent_genome: dict[str, Any]
    mutation_operators: list[str]
    random_seed: int
    data_split_versions: dict[str, str]
    feature_schema_version: str
    model_version: str
    metrics: dict[str, Any]
    complexity: dict[str, Any]
    promotion_or_rejection_reason: str
    protected_hub_checks: dict[str, Any]
    validity_checks: dict[str, Any]
    bo_audit: BOAuditFields = field(default_factory=BOAuditFields)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["bo_audit"] = self.bo_audit.to_dict()
        return payload


def build_candidate_audit_record(
    candidate: Mapping[str, Any],
    *,
    parent_genome: Mapping[str, Any] | None = None,
    mutation_operators: list[str] | None = None,
    random_seed: int = 42,
    data_split_versions: Mapping[str, str] | None = None,
    feature_schema_version: str = "feature_schema_v1",
    model_version: str = "mvp",
    reason: str | None = None,
) -> CandidateAuditRecord:
    trace = candidate.get("bo_acquisition_trace", candidate.get("trace", {})) or {}
    bo_state = candidate.get("bo_activation_state", {}) or {}
    bo_audit = BOAuditFields(
        candidate_pool_id=candidate.get("candidate_pool_id"),
        bo_surrogate_version=candidate.get("bo_surrogate_version", "fallback_or_mvp_surrogate"),
        acquisition_function=candidate.get("acquisition_function", "expected_improvement_with_uncertainty"),
        expected_improvement=_optional_float(trace.get("expected_improvement")),
        uncertainty_estimate=_optional_float(trace.get("uncertainty")),
        niche_undercoverage_bonus=_optional_float(trace.get("niche_undercoverage_bonus")),
        bo_activation_trigger_state=dict(bo_state),
        bo_fallback_deactivation_reason=candidate.get("fallback_reason"),
        optimizer_mode_used=str(candidate.get("optimizer_mode", "evo_dev_delayed_bo")),
        evals_to_threshold=_optional_int(candidate.get("evals_to_threshold")),
        auc_of_best_fitness=_optional_float(candidate.get("auc_of_best_fitness")),
        per_context_optimizer_comparison_results=dict(candidate.get("per_context_optimizer_comparison_results", {})),
        mistake_relevance_bonus=_optional_float(trace.get("mistake_relevance")),
        cost_penalty=_optional_float(trace.get("cost_penalty")),
        complexity_penalty=_optional_float(trace.get("complexity_penalty", candidate.get("complexity_penalty"))),
        final_acquisition_score=_optional_float(trace.get("acquisition_score")),
        selected_by=str(candidate.get("selection_source", "evo_dev_no_bo")),
        evaluation_decision_reason=str(candidate.get("selection_reason", candidate.get("resource_reason", "not_recorded"))),
    )
    return CandidateAuditRecord(
        candidate_id=str(candidate.get("candidate_id", candidate.get("candidate_name", "candidate"))),
        genome_version=str(candidate.get("genome_version", candidate.get("genome", {}).get("genome_version", "unknown"))),
        parent_genome=dict(parent_genome or candidate.get("parent_genome", {})),
        mutation_operators=list(mutation_operators or candidate.get("mutation_operators", candidate.get("mutation_targets", []))),
        random_seed=int(candidate.get("random_seed", random_seed)),
        data_split_versions=dict(data_split_versions or candidate.get("data_split_versions", {
            "training": "training_set",
            "evolution_validation": "evolution_validation_set",
            "promotion_holdout": "promotion_holdout_set",
            "locked_final_test": "locked_final_test_set",
        })),
        feature_schema_version=str(candidate.get("feature_schema_version", feature_schema_version)),
        model_version=str(candidate.get("model_version", model_version)),
        metrics=dict(candidate.get("metrics", {})),
        complexity=dict(candidate.get("complexity", {})),
        promotion_or_rejection_reason=str(reason or candidate.get("promotion_or_rejection_reason", candidate.get("status", "unknown"))),
        protected_hub_checks=dict(candidate.get("protected_hub_checks", {
            "passed": bool(candidate.get("protected_hub_checks_passed", False)),
        })),
        validity_checks=dict(candidate.get("validity_checks", {
            "passed": bool(candidate.get("valid", candidate.get("validity_first_checks_passed", False))),
            "reasons": candidate.get("validity_reasons", []),
        })),
        bo_audit=bo_audit,
    )


def build_audit_record_from_lifecycle(result: Any, *, random_seed: int = 42) -> CandidateAuditRecord:
    payload = result.to_dict() if hasattr(result, "to_dict") else dict(result)
    mutation_result = payload.get("mutation_result", {}) or {}
    candidate_payload = {
        "candidate_id": payload.get("candidate_name"),
        "genome_version": (mutation_result.get("genome", {}) or {}).get("genome_version", "unknown"),
        "mutation_targets": payload.get("mutation_targets", []),
        "random_seed": random_seed,
        "metrics": payload.get("metrics", {}),
        "complexity": payload.get("complexity", {}),
        "status": payload.get("status"),
        "protected_hub_checks_passed": payload.get("status") != "rejected" or "protected" not in " ".join(payload.get("audit_log", [])),
        "validity_checks": payload.get("validity_report", {}),
        "bo_acquisition_trace": payload.get("bo_acquisition_trace", {}),
        "bo_activation_state": payload.get("bo_activation_state", {}),
        "selection_source": payload.get("selection_source", "evo_dev_no_bo"),
        "selection_reason": payload.get("audit_log", ["not_recorded"])[-1] if payload.get("audit_log") else "not_recorded",
    }
    return build_candidate_audit_record(
        candidate_payload,
        parent_genome=mutation_result.get("mutation_records", [{}])[0].get("before", {}) if mutation_result.get("mutation_records") else {},
        mutation_operators=payload.get("mutation_targets", []),
        random_seed=random_seed,
        reason=payload.get("status", "unknown"),
    )


def validate_audit_record(record: CandidateAuditRecord | Mapping[str, Any]) -> None:
    payload = record.to_dict() if isinstance(record, CandidateAuditRecord) else dict(record)
    missing = [field_name for field_name in REQUIRED_AUDIT_FIELDS if field_name not in payload]
    if missing:
        raise ValueError(f"Candidate audit record missing required fields: {missing}")


def write_audit_jsonl(path: str | Path, record: CandidateAuditRecord) -> None:
    validate_audit_record(record)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    target.write_text(existing + json.dumps(record.to_dict(), sort_keys=True) + "\n", encoding="utf-8")


def save_candidate_audit(db_path: str, run_id: str, record: CandidateAuditRecord) -> None:
    validate_audit_record(record)
    create_schema(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO evo_dev_candidate_audits (run_id, candidate_id, genome_version, audit_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                run_id,
                record.candidate_id,
                record.genome_version,
                json.dumps(record.to_dict(), sort_keys=True),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
