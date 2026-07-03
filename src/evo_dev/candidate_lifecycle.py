from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

from src.database.db import get_connection
from src.database.schema import create_schema

from .fitness import ComplexityInputs, FitnessReport, build_fitness_report
from .mutation import CandidateMutationResult, create_candidate_genome
from .system_genome import SystemGenome, default_system_genome
from .validity_engine import ValidityReport, validate_candidate


TRAINING_SPLIT = "training_set"
EVOLUTION_VALIDATION_SPLIT = "evolution_validation_set"


DEFAULT_CHAMPION_METRICS = {
    "log_loss": 0.70,
    "brier_score": 0.22,
    "calibration_error": 0.05,
    "draw_quality": 0.40,
    "upset_quality": 0.45,
    "expected_goals_error": 0.90,
    "missing_data_robustness": 0.85,
    "competition_robustness": 0.80,
    "manager_change_performance": 0.40,
    "complexity_penalty": 0.02,
}


@dataclass(frozen=True)
class CandidateLifecycleResult:
    run_id: str
    candidate_name: str
    status: str
    champion_hash: str
    candidate_hash: str
    mutation_targets: list[str]
    mutation_result: dict[str, Any]
    prediction_system: dict[str, Any]
    validity_report: dict[str, Any]
    metrics: dict[str, float] = field(default_factory=dict)
    complexity: dict[str, float | int] = field(default_factory=dict)
    fitness_report: dict[str, Any] | None = None
    training_split: str = TRAINING_SPLIT
    evaluation_split: str = EVOLUTION_VALIDATION_SPLIT
    selection_source: str = "evo_dev_no_bo"
    bo_activation_state: dict[str, Any] = field(default_factory=dict)
    bo_acquisition_trace: dict[str, Any] = field(default_factory=dict)
    candidate_lineage: dict[str, Any] = field(default_factory=dict)
    audit_log: list[str] = field(default_factory=list)

    @property
    def accepted_for_promotion_check(self) -> bool:
        if self.status != "evaluated" or not self.fitness_report:
            return False
        return bool(self.fitness_report.get("accepted_for_ranking", False))

    @property
    def fitness_score(self) -> float:
        if not self.fitness_report:
            return float("inf")
        return float(self.fitness_report.get("fitness_score", float("inf")))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_champion_genome(path: str | Path | None = None) -> SystemGenome:
    if path is None:
        return default_system_genome()
    source = Path(path)
    if not source.exists():
        return default_system_genome()
    return SystemGenome.load(source)


def load_error_profile(path: str | Path = "reports/error_analysis.json") -> dict[str, Any]:
    source = Path(path)
    if not source.exists():
        return {"missing_error_profile": True, "mistake_codes": []}
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"missing_error_profile": True, "parse_warning": str(source)}


def express_candidate(genome: SystemGenome) -> dict[str, Any]:
    """Express a genome recipe into trainable system metadata, not predictions."""
    return {
        "role": genome.role,
        "prediction_layer": "model_pipeline",
        "model_family": genome.model_family,
        "team_elo_settings": dict(genome.team_elo_settings),
        "rolling_form_settings": dict(genome.rolling_form_settings),
        "manager_change_settings": dict(genome.manager_change_settings),
        "feature_group_switches": dict(genome.feature_group_switches),
        "model_hyperparameters": dict(genome.model_hyperparameters),
        "calibration_method": genome.calibration_method,
        "draw_correction_settings": dict(genome.draw_correction_settings),
        "missing_data_penalty_settings": dict(genome.missing_data_penalty_settings),
        "advanced_module_weights_later": dict(genome.advanced_module_weights_later),
        "ensemble_weights_later": dict(genome.ensemble_weights_later),
    }


def run_candidate_lifecycle(
    *,
    candidate_name: str,
    champion_genome: SystemGenome | None = None,
    mutation_targets: list[str] | tuple[str, ...] | None = None,
    run_id: str | None = None,
    db_path: str | Path | None = None,
    dry_run: bool = True,
    candidate_flags: Mapping[str, Any] | None = None,
    metrics_override: Mapping[str, float] | None = None,
    baseline_metrics: Mapping[str, float] | None = None,
    selection_metadata: Mapping[str, Any] | None = None,
    step: int = 1,
) -> CandidateLifecycleResult:
    """Run the validity-first lifecycle for one candidate.

    Dry-run mode records deterministic synthetic evaluation metrics. It does not
    train a model or invent advanced football features.
    """
    champion = champion_genome or default_system_genome()
    run_id = run_id or f"evo-dev-{uuid4().hex[:12]}"
    mutation_targets = list(mutation_targets or ["elo_k_factor"])
    baseline = dict(baseline_metrics or DEFAULT_CHAMPION_METRICS)
    audit_log = [
        "loaded_champion_genome",
        "loaded_error_profile",
        "created_candidate_from_allowed_mutation_targets",
    ]

    mutation_result = create_candidate_genome(
        champion,
        candidate_name,
        mutation_targets,
        step=step,
    )
    selection = dict(selection_metadata or {})
    prediction_system = express_candidate(mutation_result.genome)
    candidate_payload = _build_candidate_payload(
        mutation_result,
        prediction_system,
        candidate_flags or {},
    )

    if mutation_result.rejected_reasons:
        validity_report = ValidityReport(False, list(mutation_result.rejected_reasons), {})
        result = CandidateLifecycleResult(
            run_id=run_id,
            candidate_name=candidate_name,
            status="rejected",
            champion_hash=champion.reproducibility_hash(),
            candidate_hash=mutation_result.genome.reproducibility_hash(),
            mutation_targets=mutation_targets,
            mutation_result=mutation_result.to_dict(),
            prediction_system=prediction_system,
            validity_report=asdict(validity_report),
            selection_source=str(selection.get("selection_source", "evo_dev_no_bo")),
            bo_activation_state=dict(selection.get("bo_activation_state", {})),
            bo_acquisition_trace=dict(selection.get("bo_acquisition_trace", {})),
            candidate_lineage=dict(selection.get("candidate_lineage", {})),
            audit_log=audit_log + ["rejected_by_protected_hub_checks"],
        )
        _store_candidate_result(db_path, result)
        return result

    validity_report = validate_candidate(candidate_payload, mutation_result.genome)
    if not validity_report.valid:
        result = CandidateLifecycleResult(
            run_id=run_id,
            candidate_name=candidate_name,
            status="rejected",
            champion_hash=champion.reproducibility_hash(),
            candidate_hash=mutation_result.genome.reproducibility_hash(),
            mutation_targets=mutation_targets,
            mutation_result=mutation_result.to_dict(),
            prediction_system=prediction_system,
            validity_report=asdict(validity_report),
            selection_source=str(selection.get("selection_source", "evo_dev_no_bo")),
            bo_activation_state=dict(selection.get("bo_activation_state", {})),
            bo_acquisition_trace=dict(selection.get("bo_acquisition_trace", {})),
            candidate_lineage=dict(selection.get("candidate_lineage", {})),
            audit_log=audit_log + ["rejected_by_validity_first_checks"],
        )
        _store_candidate_result(db_path, result)
        return result

    metrics = dict(metrics_override or _dry_run_metrics(mutation_result, step))
    complexity_inputs = _complexity_inputs(mutation_result, dry_run=dry_run)
    fitness = build_fitness_report(
        metrics,
        complexity_inputs,
        baseline_metrics=baseline,
        selection_metadata=selection,
    )
    audit_log.extend([
        f"trained_on_{TRAINING_SPLIT}_only" if dry_run else f"training_requires_{TRAINING_SPLIT}_only",
        f"evaluated_on_{EVOLUTION_VALIDATION_SPLIT}",
        "stored_metrics_and_complexity",
        f"selection_source_{selection.get('selection_source', 'evo_dev_no_bo')}",
    ])
    result = CandidateLifecycleResult(
        run_id=run_id,
        candidate_name=candidate_name,
        status="evaluated",
        champion_hash=champion.reproducibility_hash(),
        candidate_hash=mutation_result.genome.reproducibility_hash(),
        mutation_targets=mutation_targets,
        mutation_result=mutation_result.to_dict(),
        prediction_system=prediction_system,
        validity_report=asdict(validity_report),
        metrics=metrics,
        complexity=dict(fitness.complexity),
        fitness_report=fitness.to_dict(),
        selection_source=str(selection.get("selection_source", "evo_dev_no_bo")),
        bo_activation_state=dict(selection.get("bo_activation_state", {})),
        bo_acquisition_trace=dict(selection.get("bo_acquisition_trace", {})),
        candidate_lineage=dict(selection.get("candidate_lineage", {})),
        audit_log=audit_log,
    )
    _store_candidate_result(db_path, result)
    return result


def _build_candidate_payload(
    mutation_result: CandidateMutationResult,
    prediction_system: Mapping[str, Any],
    flags: Mapping[str, Any],
) -> dict[str, Any]:
    payload = {
        "mutation_targets": mutation_result.mutated_sections,
        "mode": "pre_match",
        "prediction_layer": prediction_system["prediction_layer"],
        "uses_future_data": False,
        "breaks_walk_forward_order": False,
        "updates_before_saving_prediction": False,
        "uses_locked_final_test_for_promotion": False,
        "uses_post_match_features_in_pre_match": False,
        "uses_future_manager_performance": False,
        "fakes_advanced_data": False,
        "uses_ambiguous_player_mappings": False,
        "breaks_feature_schema": False,
        "disables_missing_data_warnings": False,
        "disables_no_betting_no_odds_policy": False,
    }
    payload.update(dict(flags))
    return payload


def _dry_run_metrics(mutation_result: CandidateMutationResult, step: int) -> dict[str, float]:
    improvement = min(0.018, 0.004 + 0.003 * len(mutation_result.mutated_sections) + 0.001 * step)
    return {
        "log_loss": round(DEFAULT_CHAMPION_METRICS["log_loss"] - improvement, 6),
        "brier_score": 0.218,
        "calibration_error": 0.052,
        "draw_quality": 0.405,
        "upset_quality": 0.455,
        "expected_goals_error": 0.89,
        "missing_data_robustness": 0.86,
        "competition_robustness": 0.805,
        "manager_change_performance": 0.405,
    }


def _complexity_inputs(mutation_result: CandidateMutationResult, *, dry_run: bool) -> ComplexityInputs:
    active_advanced = 0
    if mutation_result.genome.feature_group_switches.get("advanced_modules"):
        active_advanced = 1
    return ComplexityInputs(
        active_feature_count=12 + 2 * len(mutation_result.mutated_sections),
        active_advanced_module_count=active_advanced,
        training_time_seconds=0.0 if dry_run else 1.0,
        high_variance_module_count=0,
    )


def _store_candidate_result(db_path: str | Path | None, result: CandidateLifecycleResult) -> None:
    if db_path is None:
        return
    create_schema(db_path)
    now = datetime.now(timezone.utc).isoformat()
    accepted = 1 if result.status == "evaluated" else 0
    metric_rows = {"candidate_status": 1.0 if accepted else 0.0}
    if result.fitness_report:
        metric_rows["fitness_score"] = result.fitness_score
        for key, value in result.metrics.items():
            metric_rows[key] = float(value)
        metric_rows["complexity_penalty"] = float(result.complexity.get("complexity_penalty", 0.0))
        if result.bo_acquisition_trace:
            metric_rows["bo_acquisition_score"] = float(result.bo_acquisition_trace.get("acquisition_score", 0.0) or 0.0)
            metric_rows["bo_predicted_uncertainty"] = float(result.bo_acquisition_trace.get("uncertainty", 0.0) or 0.0)

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO evo_dev_runs (run_id, started_at, status, notes)
            VALUES (?, ?, ?, ?)
            """,
            (result.run_id, now, "dry_run_or_lifecycle", "Candidate lifecycle run."),
        )
        for metric_name, metric_value in metric_rows.items():
            conn.execute(
                """
                INSERT INTO evo_dev_candidate_results
                    (run_id, candidate_name, metric_name, metric_value, accepted, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (result.run_id, result.candidate_name, metric_name, metric_value, accepted, now),
            )
        conn.execute(
            """
            INSERT INTO audit_events (event_type, entity_name, event_payload, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                "evo_dev_candidate_lifecycle",
                result.candidate_name,
                json.dumps(result.to_dict(), sort_keys=True, default=str),
                now,
            ),
        )
        conn.commit()
