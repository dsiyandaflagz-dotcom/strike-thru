from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Any

from .protected_hubs import PROTECTED_HUBS, assert_mutation_allowed, check_mutation_allowed
from .rule_registry import list_rules


DEFAULT_ALLOWED_MUTATION_PERMISSIONS = {
    "team_elo_settings",
    "rolling_form_settings",
    "manager_change_settings",
    "feature_group_switches",
    "model_family",
    "model_hyperparameters",
    "calibration_method",
    "draw_correction_settings",
    "missing_data_penalty_settings",
    "context_expression_rules",
    "complexity_penalty_settings",
    "ensemble_weights_later",
    "advanced_module_weights_later",
    "optimizer_mode",
    "bo_activation_policy",
    "bo_candidate_selector_enabled",
    "bo_candidate_selector_config",
    "niche_bo_enabled",
    "niche_bo_config",
}


@dataclass(frozen=True)
class SystemGenome:
    genome_name: str = "football_intelligence_mvp"
    genome_version: str = "v1"
    role: str = "system_improvement_only"
    optimizer_mode: str = "evo_dev_delayed_bo"
    allowed_optimizer_modes: list[str] = field(default_factory=lambda: [
        "random_baseline",
        "bo",
        "niche_bo",
        "evo_dev_no_bo",
        "evo_dev_delayed_bo",
    ])
    bo_activation_policy: dict[str, Any] = field(default_factory=lambda: {
        "valid_evaluations": 50,
        "generations_completed": 5,
        "champion_stagnation_generations": 3,
        "fallback_to_evo_dev": True,
    })
    bo_candidate_selector_enabled: bool = True
    bo_candidate_selector_config: dict[str, Any] = field(default_factory=lambda: {
        "candidate_pool_size": 20,
        "min_training_points": 50,
        "acquisition_function": "expected_improvement_with_uncertainty",
        "uncertainty_weight": 0.35,
        "expected_improvement_weight": 0.50,
        "niche_value_weight": 0.10,
        "complexity_penalty_weight": 0.05,
    })
    niche_bo_enabled: bool = False
    niche_bo_config: dict[str, Any] = field(default_factory=lambda: {
        "benchmark_backup_only": True,
        "replace_map_elites": False,
    })
    team_elo_settings: dict[str, Any] = field(default_factory=lambda: {
        "starting_rating": 1500,
        "k_factor": 30,
        "home_advantage": 60,
        "neutral_home_advantage": 0,
        "max_goal_difference_multiplier": 1.75,
    })
    rolling_form_settings: dict[str, Any] = field(default_factory=lambda: {
        "windows": [5, 10],
        "neutral_points_per_game": 1.0,
        "exclude_current_match": True,
    })
    manager_change_settings: dict[str, Any] = field(default_factory=lambda: {
        "enabled": True,
        "transition_window_matches": 10,
        "no_future_manager_outcomes": True,
    })
    feature_group_switches: dict[str, bool] = field(default_factory=lambda: {
        "elo": True,
        "rolling_form": True,
        "venue": True,
        "manager_change": True,
        "advanced_modules": False,
    })
    model_family: str = "elo_baseline_or_sklearn_classifier"
    model_hyperparameters: dict[str, Any] = field(default_factory=lambda: {
        "random_seed": 42,
        "max_iter": 1000,
    })
    ensemble_weights_later: dict[str, float] = field(default_factory=dict)
    advanced_module_weights_later: dict[str, float] = field(default_factory=dict)
    calibration_method: str = "none_mvp"
    draw_correction_settings: dict[str, Any] = field(default_factory=lambda: {
        "enabled": False,
        "method": "future_validation_required",
    })
    missing_data_penalty_settings: dict[str, Any] = field(default_factory=lambda: {
        "enabled": True,
        "neutral_defaults": True,
        "warn_on_advanced_missing": True,
    })
    context_expression_rules: dict[str, Any] = field(default_factory=lambda: {
        "llm_may_change_probabilities": False,
        "explanations_grounded_in_features": True,
    })
    complexity_penalty_settings: dict[str, Any] = field(default_factory=lambda: {
        "enabled": True,
        "max_feature_count_without_penalty": 40,
        "penalty_per_extra_feature": 0.001,
    })
    allowed_mutation_permissions: list[str] = field(default_factory=lambda: sorted(DEFAULT_ALLOWED_MUTATION_PERMISSIONS))
    protected_hubs: list[str] = field(default_factory=lambda: sorted(PROTECTED_HUBS))
    rule_ids: list[str] = field(default_factory=lambda: [rule["rule_id"] for rule in list_rules()])

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def reproducibility_hash(self) -> str:
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SystemGenome":
        allowed_fields = set(cls.__dataclass_fields__)
        unknown = sorted(set(payload) - allowed_fields)
        if unknown:
            raise ValueError(f"Unknown genome fields: {unknown}")
        return cls(**payload)

    @classmethod
    def load(cls, path: str | Path) -> "SystemGenome":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(payload)

    def check_mutation(self, target: str):
        return check_mutation_allowed(target, self.allowed_mutation_permissions)

    def with_mutation(self, target: str, value: Any) -> "SystemGenome":
        """Return a mutated genome only for explicitly permitted non-protected sections."""
        assert_mutation_allowed(target, self.allowed_mutation_permissions)
        payload = self.to_dict()
        if target not in payload:
            raise ValueError(f"Genome has no mutable section named: {target}")
        payload[target] = value
        return SystemGenome.from_dict(payload)


def default_system_genome() -> SystemGenome:
    return SystemGenome()


def save_default_genome(path: str | Path) -> SystemGenome:
    genome = default_system_genome()
    genome.save(path)
    return genome
