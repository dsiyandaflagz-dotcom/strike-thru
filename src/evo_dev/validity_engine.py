from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from .protected_hubs import check_mutation_allowed
from .system_genome import SystemGenome, default_system_genome


REQUIRED_TRUE_FLAGS = {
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
    "bo_ranked_without_protected_hub_pass": False,
    "bo_ranked_without_validity_pass": False,
    "bo_uses_locked_final_test": False,
    "bo_selects_with_post_match_leakage": False,
    "bo_promotes_directly": False,
    "bo_replaces_promotion_gates": False,
}


FAILURE_MESSAGES = {
    "uses_future_data": "Candidate uses future data.",
    "breaks_walk_forward_order": "Candidate breaks walk-forward order.",
    "updates_before_saving_prediction": "Candidate updates state before saving prediction.",
    "uses_locked_final_test_for_promotion": "Candidate uses locked final test for promotion.",
    "uses_post_match_features_in_pre_match": "Candidate uses post-match features in pre-match mode.",
    "uses_future_manager_performance": "Candidate uses future manager performance.",
    "fakes_advanced_data": "Candidate fakes advanced data.",
    "uses_ambiguous_player_mappings": "Candidate uses ambiguous player mappings.",
    "breaks_feature_schema": "Candidate breaks feature schema.",
    "disables_missing_data_warnings": "Candidate disables missing-data warnings.",
    "disables_no_betting_no_odds_policy": "Candidate disables no-betting/no-odds policy.",
    "bo_ranked_without_protected_hub_pass": "BO ranked a candidate before protected hub checks passed.",
    "bo_ranked_without_validity_pass": "BO ranked a candidate before validity-first checks passed.",
    "bo_uses_locked_final_test": "BO attempted to use locked final test information.",
    "bo_selects_with_post_match_leakage": "BO attempted to select candidates using post-match leakage.",
    "bo_promotes_directly": "BO attempted to promote a candidate directly.",
    "bo_replaces_promotion_gates": "BO attempted to replace Evo-Dev promotion gates.",
}


@dataclass(frozen=True)
class ValidityReport:
    valid: bool
    reasons: list[str] = field(default_factory=list)
    checked_flags: dict[str, bool] = field(default_factory=dict)

    def raise_if_invalid(self) -> None:
        if not self.valid:
            raise ValueError("; ".join(self.reasons))


def validate_candidate(
    candidate: Mapping[str, Any],
    genome: SystemGenome | None = None,
) -> ValidityReport:
    """Reject invalid Evo-Dev candidates before training begins."""
    active_genome = genome or default_system_genome()
    reasons: list[str] = []
    checked_flags: dict[str, bool] = {}

    for flag, invalid_value in REQUIRED_TRUE_FLAGS.items():
        value = bool(candidate.get(flag, False))
        checked_flags[flag] = value
        if value is invalid_value and invalid_value is True:
            reasons.append(FAILURE_MESSAGES[flag])
        elif value and invalid_value is False:
            reasons.append(FAILURE_MESSAGES[flag])

    for target in candidate.get("mutation_targets", []) or []:
        check = check_mutation_allowed(str(target), active_genome.allowed_mutation_permissions)
        if not check.allowed:
            reasons.append(check.reason)

    if candidate.get("mode") == "pre_match" and candidate.get("post_match_feature_columns"):
        reasons.append("Candidate supplied post-match feature columns in pre-match mode.")

    if candidate.get("prediction_layer") == "evo_dev":
        reasons.append("Evo-Dev must not predict matches directly.")

    if candidate.get("selection_source") in {"bo", "niche_bo"}:
        if not candidate.get("protected_hub_checks_passed", False):
            reasons.append(FAILURE_MESSAGES["bo_ranked_without_protected_hub_pass"])
        if not candidate.get("validity_first_checks_passed", False):
            reasons.append(FAILURE_MESSAGES["bo_ranked_without_validity_pass"])
        if candidate.get("checked_split") == "locked_final_test_set":
            reasons.append(FAILURE_MESSAGES["bo_uses_locked_final_test"])

    if candidate.get("bo_attempts_direct_promotion"):
        reasons.append(FAILURE_MESSAGES["bo_promotes_directly"])

    if candidate.get("bo_replaces_promotion_gates"):
        reasons.append(FAILURE_MESSAGES["bo_replaces_promotion_gates"])

    return ValidityReport(valid=not reasons, reasons=reasons, checked_flags=checked_flags)


def assert_candidate_valid(candidate: Mapping[str, Any], genome: SystemGenome | None = None) -> None:
    validate_candidate(candidate, genome).raise_if_invalid()
