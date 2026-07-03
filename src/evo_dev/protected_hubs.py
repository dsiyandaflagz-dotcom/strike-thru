from __future__ import annotations

from dataclasses import dataclass


PROTECTED_HUBS = {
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
    "bo_cannot_bypass_validity_policy",
    "bo_cannot_bypass_promotion_policy",
    "bo_cannot_use_locked_test_policy",
    "source_policy_guard",
    "source_terms_guard",
    "rate_limit_guard",
    "api_key_env_only_guard",
    "manual_only_source_guard",
    "no_unsafe_scraping_guard",
    "no_paywall_bypass_guard",
    "no_betting_odds_bookmaker_guard",
    "raw_source_cache_integrity",
    "source_provenance_integrity",
    "source_coverage_matrix_integrity",
    "feature_provenance_integrity",
    "fetch_audit_log_integrity",
    "data_harvest_no_future_leakage_guard",
    "current_minute_cutoff",
    "forbidden_endpoint_block",
}


@dataclass(frozen=True)
class MutationCheck:
    allowed: bool
    target: str
    reason: str


def list_protected_hubs() -> list[str]:
    return sorted(PROTECTED_HUBS)


def is_protected_hub(target: str) -> bool:
    return target in PROTECTED_HUBS


def check_mutation_allowed(target: str, allowed_permissions: set[str] | list[str] | tuple[str, ...]) -> MutationCheck:
    """Deny protected or unknown mutations by default."""
    permissions = set(allowed_permissions)
    if is_protected_hub(target):
        return MutationCheck(False, target, f"Mutation blocked: {target} is a protected hub.")
    if target not in permissions:
        return MutationCheck(False, target, f"Mutation denied: permission for {target} is unknown.")
    return MutationCheck(True, target, "Mutation allowed by explicit genome permission.")


def assert_mutation_allowed(target: str, allowed_permissions: set[str] | list[str] | tuple[str, ...]) -> None:
    check = check_mutation_allowed(target, allowed_permissions)
    if not check.allowed:
        raise ValueError(check.reason)
