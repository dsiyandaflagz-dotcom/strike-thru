from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .mistake_taxonomy import MistakeCode, get_mistake_definition
from .protected_hubs import check_mutation_allowed
from .system_genome import SystemGenome, default_system_genome


@dataclass(frozen=True)
class MutationPlan:
    mistake_code: str
    status: str
    actions: list[str]
    mutation_targets: list[str]
    blocked_targets: list[str] = field(default_factory=list)
    kill_candidate: bool = False
    quarantine_feature_group: bool = False
    audit_required: bool = False
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_targeted_mutation_plan(
    mistake_code: str | MistakeCode,
    genome: SystemGenome | None = None,
) -> MutationPlan:
    active_genome = genome or default_system_genome()
    definition = get_mistake_definition(mistake_code)
    if definition.kill_candidate:
        return MutationPlan(
            mistake_code=definition.code.value,
            status="killed",
            actions=list(definition.allowed_actions),
            mutation_targets=[],
            kill_candidate=True,
            quarantine_feature_group=True,
            audit_required=True,
            notes=["Leakage-suspected candidate is killed before training or promotion."],
        )

    allowed_targets: list[str] = []
    blocked_targets: list[str] = []
    notes: list[str] = []
    for target in definition.allowed_mutation_targets:
        check = check_mutation_allowed(target, active_genome.allowed_mutation_permissions)
        if check.allowed:
            allowed_targets.append(target)
        else:
            blocked_targets.append(target)
            notes.append(check.reason)

    status = "planned" if allowed_targets else "blocked"
    return MutationPlan(
        mistake_code=definition.code.value,
        status=status,
        actions=list(definition.allowed_actions),
        mutation_targets=allowed_targets,
        blocked_targets=blocked_targets,
        notes=notes,
    )


def build_mutation_plans(
    mistake_codes: list[str | MistakeCode],
    genome: SystemGenome | None = None,
) -> list[MutationPlan]:
    return [build_targeted_mutation_plan(code, genome) for code in mistake_codes]


def apply_plan_as_candidate_metadata(plan: MutationPlan) -> dict[str, Any]:
    """Return candidate metadata; this does not mutate protected hubs or train models."""
    return {
        "mistake_code": plan.mistake_code,
        "mutation_targets": plan.mutation_targets,
        "candidate_generation_source": "mistake_taxonomy",
        "bo_role": "rank_already_generated_valid_candidates_only",
        "candidate_status": "killed" if plan.kill_candidate else plan.status,
        "requires_no_leakage_audit": plan.audit_required,
        "quarantine_feature_group": plan.quarantine_feature_group,
        "actions": plan.actions,
    }
