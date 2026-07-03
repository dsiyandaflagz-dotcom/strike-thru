from src.evo_dev.protected_hubs import (
    PROTECTED_HUBS,
    check_mutation_allowed,
    is_protected_hub,
    list_protected_hubs,
)
from src.evo_dev.rule_registry import get_rule, list_rules
from src.evo_dev.system_genome import default_system_genome


def test_required_protected_hubs_are_registered() -> None:
    required = {
        "no_leakage_checks",
        "walk_forward_prediction_order",
        "prediction_saved_before_result_update",
        "date_based_validation",
        "feature_schema",
        "database_integrity",
        "model_registry",
        "current_team_elo_state",
        "current_player_elo_state",
        "calibration_checks",
        "validation_split_integrity",
        "promotion_holdout_set",
        "locked_final_test_set",
        "raw_data_integrity",
        "entity_resolution_confidence_rules",
        "no_fake_advanced_data_policy",
        "no_betting_no_odds_policy",
        "audit_logging",
    }

    assert required.issubset(PROTECTED_HUBS)
    assert list_protected_hubs() == sorted(PROTECTED_HUBS)
    assert is_protected_hub("locked_final_test_set") is True


def test_protected_hub_mutation_is_blocked() -> None:
    genome = default_system_genome()
    check = genome.check_mutation("locked_final_test_set")

    assert check.allowed is False
    assert "protected hub" in check.reason


def test_unknown_permission_is_denied() -> None:
    check = check_mutation_allowed("unknown_new_section", {"model_family"})

    assert check.allowed is False
    assert "unknown" in check.reason


def test_explicit_permission_allows_non_protected_mutation() -> None:
    check = check_mutation_allowed("model_family", {"model_family"})

    assert check.allowed is True


def test_evo_dev_rules_are_available() -> None:
    rules = list_rules()
    assert any(rule["rule_id"] == "genome_is_recipe" for rule in rules)
    assert get_rule("protected_hubs_immutable").enforcement

