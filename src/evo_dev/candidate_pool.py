from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping

from .mistake_taxonomy import MistakeCode, classify_error_analysis
from .mutation import MUTATION_TARGET_TO_SECTION, create_candidate_genome
from .system_genome import SystemGenome, default_system_genome
from .targeted_mutation import build_mutation_plans
from .validity_engine import validate_candidate


DEFAULT_POOL_MUTATION_TARGETS = [
    "elo_k_factor",
    "home_advantage",
    "rolling_windows",
    "manager_change_windows",
    "manager_change_weights",
    "feature_group_switches",
    "model_hyperparameters",
    "draw_correction",
    "calibration_method",
    "missing_data_penalties",
    "ensemble_weights_later",
    "advanced_module_weights_later",
]


@dataclass(frozen=True)
class CandidatePoolItem:
    candidate_id: str
    candidate_name: str
    mutation_targets: list[str]
    genome: dict[str, Any]
    candidate_config_hash: str
    lineage: dict[str, Any]
    protected_hub_checks_passed: bool
    validity_first_checks_passed: bool
    validity_reasons: list[str] = field(default_factory=list)
    mistake_relevance: float = 0.0
    novelty_score: float = 0.0
    niche: str = "general"
    cost: float = 1.0
    complexity_penalty: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def generate_candidate_pool(
    champion_genome: SystemGenome | None = None,
    *,
    population_size: int = 6,
    error_profile: Mapping[str, Any] | None = None,
    novelty_state: Mapping[str, Any] | None = None,
    archive_gaps: list[str] | None = None,
    youth_injection: bool = True,
    resource_limits: Mapping[str, Any] | None = None,
) -> list[CandidatePoolItem]:
    """Generate Evo-Dev candidates before BO ranking.

    BO does not create candidates here; it may only rank valid items returned by
    this Evo-Dev-owned pool.
    """
    champion = champion_genome or default_system_genome()
    max_pool = int((resource_limits or {}).get("max_candidate_pool_size", population_size) or population_size)
    pool_size = max(1, min(population_size, max_pool))
    planned_targets = _targets_from_mistakes(error_profile or {})
    if not planned_targets:
        planned_targets = list(DEFAULT_POOL_MUTATION_TARGETS)

    pool: list[CandidatePoolItem] = []
    for index in range(pool_size):
        target = planned_targets[index % len(planned_targets)]
        mutation = create_candidate_genome(
            champion,
            f"candidate_pool_{index + 1}",
            [target],
            step=index + 1,
        )
        protected_passed = mutation.accepted
        validation_payload = {
            "mutation_targets": mutation.mutated_sections,
            "mode": "pre_match",
            "prediction_layer": "model_pipeline",
            "protected_hub_checks_passed": protected_passed,
            "validity_first_checks_passed": True,
        }
        validity = validate_candidate(validation_payload, mutation.genome)
        validity_passed = protected_passed and validity.valid
        pool.append(CandidatePoolItem(
            candidate_id=f"pool_candidate_{index + 1}",
            candidate_name=f"candidate_pool_{index + 1}",
            mutation_targets=[target],
            genome=mutation.genome.to_dict(),
            candidate_config_hash=mutation.genome.reproducibility_hash(),
            lineage={
                "source": "evo_dev_candidate_pool",
                "mistake_taxonomy_driven": bool(error_profile),
                "novelty_state_used": bool(novelty_state),
                "archive_gap": (archive_gaps or ["general"])[index % len(archive_gaps or ["general"])],
                "youth_injection": bool(youth_injection and index == pool_size - 1),
                "mutation_records": [record.to_dict() for record in mutation.mutation_records],
            },
            protected_hub_checks_passed=protected_passed,
            validity_first_checks_passed=validity_passed,
            validity_reasons=list(mutation.rejected_reasons) + list(validity.reasons),
            mistake_relevance=_mistake_relevance(target, error_profile or {}),
            novelty_score=float((novelty_state or {}).get("default_novelty", 0.1 + 0.01 * index)),
            niche=(archive_gaps or ["general"])[index % len(archive_gaps or ["general"])],
            cost=1.0 + 0.05 * index,
            complexity_penalty=0.01 * len(mutation.mutated_sections),
        ))
    return pool


def valid_pool_as_dicts(pool: list[CandidatePoolItem]) -> list[dict[str, Any]]:
    return [item.to_dict() for item in pool if item.protected_hub_checks_passed and item.validity_first_checks_passed]


def _targets_from_mistakes(error_profile: Mapping[str, Any]) -> list[str]:
    codes = error_profile.get("mistake_codes")
    if not codes:
        codes = [code.value for code in classify_error_analysis(error_profile)]
    targets: list[str] = []
    for plan in build_mutation_plans([MistakeCode(code) for code in codes if code in MistakeCode.__members__]):
        for target in plan.mutation_targets:
            # Plans use genome sections; pool targets can use either sections or practical aliases.
            practical = next((alias for alias, section in MUTATION_TARGET_TO_SECTION.items() if section == target), target)
            targets.append(practical)
    return targets


def _mistake_relevance(target: str, error_profile: Mapping[str, Any]) -> float:
    if not error_profile:
        return 0.25
    planned = set(_targets_from_mistakes(error_profile))
    return 1.0 if target in planned else 0.35
