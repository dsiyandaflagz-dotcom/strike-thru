from src.evo_dev.mistake_taxonomy import MistakeCode
from src.evo_dev.system_genome import SystemGenome
from src.evo_dev.targeted_mutation import (
    apply_plan_as_candidate_metadata,
    build_mutation_plans,
    build_targeted_mutation_plan,
)


def test_underpredicted_draw_generates_targeted_plan() -> None:
    plan = build_targeted_mutation_plan(MistakeCode.UNDERPREDICTED_DRAW)

    assert plan.status == "planned"
    assert "increase draw prior" in plan.actions
    assert "draw_correction_settings" in plan.mutation_targets
    assert plan.kill_candidate is False


def test_new_manager_failure_targets_manager_settings_only() -> None:
    plan = build_targeted_mutation_plan("NEW_MANAGER_FAILURE")

    assert plan.status == "planned"
    assert plan.mutation_targets == ["manager_change_settings"]
    assert "test first-3, first-5, first-10 match windows" in plan.actions


def test_leakage_suspected_candidate_is_killed() -> None:
    plan = build_targeted_mutation_plan(MistakeCode.LEAKAGE_SUSPECTED)
    metadata = apply_plan_as_candidate_metadata(plan)

    assert plan.status == "killed"
    assert plan.kill_candidate is True
    assert plan.quarantine_feature_group is True
    assert plan.audit_required is True
    assert metadata["candidate_status"] == "killed"
    assert metadata["requires_no_leakage_audit"] is True


def test_targeted_mutation_respects_protected_hubs_and_permissions() -> None:
    genome = SystemGenome(allowed_mutation_permissions=["calibration_method"])
    plan = build_targeted_mutation_plan(MistakeCode.UNDERPREDICTED_DRAW, genome)

    assert plan.status == "planned"
    assert plan.mutation_targets == ["calibration_method"]
    assert "draw_correction_settings" in plan.blocked_targets
    assert plan.notes


def test_build_mutation_plans_from_multiple_codes() -> None:
    plans = build_mutation_plans([
        MistakeCode.UNDERPREDICTED_DRAW,
        MistakeCode.OVERCONFIDENT_FAVOURITE,
    ])

    assert len(plans) == 2
    assert all(plan.actions for plan in plans)
