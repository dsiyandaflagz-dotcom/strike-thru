from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .protected_hubs import check_mutation_allowed
from .system_genome import SystemGenome


MUTATION_TARGET_TO_SECTION = {
    "elo_k_factor": "team_elo_settings",
    "home_advantage": "team_elo_settings",
    "rolling_windows": "rolling_form_settings",
    "manager_change_weights": "manager_change_settings",
    "manager_change_windows": "manager_change_settings",
    "feature_group_switches": "feature_group_switches",
    "model_hyperparameters": "model_hyperparameters",
    "draw_correction": "draw_correction_settings",
    "calibration_method": "calibration_method",
    "missing_data_penalties": "missing_data_penalty_settings",
    "ensemble_weights_later": "ensemble_weights_later",
    "advanced_module_weights_later": "advanced_module_weights_later",
}


@dataclass(frozen=True)
class MutationRecord:
    target: str
    genome_section: str
    before: Any
    after: Any
    allowed: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CandidateMutationResult:
    candidate_name: str
    genome: SystemGenome
    mutation_records: list[MutationRecord] = field(default_factory=list)
    rejected_reasons: list[str] = field(default_factory=list)

    @property
    def accepted(self) -> bool:
        return not self.rejected_reasons

    @property
    def mutated_sections(self) -> list[str]:
        return sorted({record.genome_section for record in self.mutation_records if record.allowed})

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_name": self.candidate_name,
            "genome": self.genome.to_dict(),
            "mutation_records": [record.to_dict() for record in self.mutation_records],
            "rejected_reasons": list(self.rejected_reasons),
            "accepted": self.accepted,
        }


def resolve_mutation_section(target: str) -> str:
    """Map practical mutation targets to explicit mutable genome sections."""
    return MUTATION_TARGET_TO_SECTION.get(target, target)


def mutate_genome_section(genome: SystemGenome, target: str, step: int = 1) -> tuple[str, Any, Any]:
    section = resolve_mutation_section(target)
    payload = genome.to_dict()
    if section not in payload:
        raise ValueError(f"Genome has no mutable section named: {section}")

    before = payload[section]
    after = _mutated_value(section, before, target, step)
    return section, before, after


def create_candidate_genome(
    champion: SystemGenome,
    candidate_name: str,
    mutation_targets: list[str] | tuple[str, ...],
    *,
    step: int = 1,
) -> CandidateMutationResult:
    """Create a candidate by changing only explicit non-protected recipe sections."""
    genome = champion
    records: list[MutationRecord] = []
    rejected: list[str] = []

    for target in mutation_targets:
        section = resolve_mutation_section(str(target))
        check = check_mutation_allowed(section, genome.allowed_mutation_permissions)
        if not check.allowed:
            rejected.append(check.reason)
            records.append(MutationRecord(str(target), section, None, None, False, check.reason))
            continue
        try:
            section, before, after = mutate_genome_section(genome, str(target), step)
            genome = genome.with_mutation(section, after)
            records.append(MutationRecord(str(target), section, before, after, True, check.reason))
        except ValueError as exc:
            rejected.append(str(exc))
            records.append(MutationRecord(str(target), section, None, None, False, str(exc)))

    return CandidateMutationResult(
        candidate_name=candidate_name,
        genome=genome,
        mutation_records=records,
        rejected_reasons=rejected,
    )


def _mutated_value(section: str, before: Any, target: str, step: int) -> Any:
    if isinstance(before, dict):
        updated = dict(before)
    else:
        updated = before

    if section == "team_elo_settings":
        if target == "home_advantage":
            updated["home_advantage"] = float(updated.get("home_advantage", 60)) + 5.0 * step
        else:
            updated["k_factor"] = float(updated.get("k_factor", 30)) + 2.0 * step
        return updated

    if section == "rolling_form_settings":
        windows = [int(window) for window in updated.get("windows", [5, 10])]
        updated["windows"] = sorted({max(2, window + step) for window in windows})
        updated["exclude_current_match"] = True
        return updated

    if section == "manager_change_settings":
        if target == "manager_change_windows":
            updated["transition_window_matches"] = int(updated.get("transition_window_matches", 10)) + step
        else:
            updated["bounce_weight"] = round(float(updated.get("bounce_weight", 1.0)) + 0.05 * step, 4)
            updated["settling_weight"] = round(float(updated.get("settling_weight", 1.0)) + 0.03 * step, 4)
        updated["no_future_manager_outcomes"] = True
        return updated

    if section == "feature_group_switches":
        updated["manager_change"] = True
        updated["advanced_modules"] = False
        updated["mutation_probe_enabled"] = True
        return updated

    if section == "model_hyperparameters":
        updated["max_iter"] = int(updated.get("max_iter", 1000)) + 50 * step
        updated["random_seed"] = int(updated.get("random_seed", 42))
        return updated

    if section == "draw_correction_settings":
        updated["enabled"] = True
        updated["method"] = "validation_only_draw_prior"
        updated["strength"] = round(float(updated.get("strength", 0.0)) + 0.02 * step, 4)
        return updated

    if section == "missing_data_penalty_settings":
        updated["enabled"] = True
        updated["neutral_defaults"] = True
        updated["warn_on_advanced_missing"] = True
        updated["penalty_strength"] = round(float(updated.get("penalty_strength", 0.1)) + 0.01 * step, 4)
        return updated

    if section == "ensemble_weights_later":
        updated["mvp_base_model"] = round(float(updated.get("mvp_base_model", 1.0)), 4)
        return updated

    if section == "advanced_module_weights_later":
        updated["advanced_modules_disabled_until_data_exists"] = 0.0
        return updated

    if section == "calibration_method":
        return "isotonic_validation_only" if before != "isotonic_validation_only" else "platt_validation_only"

    return updated
