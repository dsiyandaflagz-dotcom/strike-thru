import pytest

from src.evo_dev.system_genome import default_system_genome
from src.evo_dev.validity_engine import assert_candidate_valid, validate_candidate


def test_valid_candidate_passes_before_training() -> None:
    report = validate_candidate({
        "mutation_targets": ["model_family"],
        "mode": "pre_match",
    })

    assert report.valid is True
    assert report.reasons == []


def test_invalid_candidate_is_rejected_before_training() -> None:
    candidate = {
        "uses_future_data": True,
        "breaks_walk_forward_order": True,
        "updates_before_saving_prediction": True,
        "uses_locked_final_test_for_promotion": True,
        "uses_post_match_features_in_pre_match": True,
        "uses_future_manager_performance": True,
        "fakes_advanced_data": True,
        "uses_ambiguous_player_mappings": True,
        "breaks_feature_schema": True,
        "disables_missing_data_warnings": True,
        "disables_no_betting_no_odds_policy": True,
    }

    report = validate_candidate(candidate)

    assert report.valid is False
    assert len(report.reasons) >= 11
    assert any("future data" in reason for reason in report.reasons)
    assert any("locked final test" in reason for reason in report.reasons)
    assert any("no-betting/no-odds" in reason for reason in report.reasons)


def test_protected_hub_mutation_rejected() -> None:
    genome = default_system_genome()
    report = validate_candidate({"mutation_targets": ["feature_schema"]}, genome)

    assert report.valid is False
    assert "protected hub" in report.reasons[0]


def test_unknown_permission_rejected() -> None:
    report = validate_candidate({"mutation_targets": ["brand_new_section"]})

    assert report.valid is False
    assert "unknown" in report.reasons[0]


def test_assert_candidate_valid_raises() -> None:
    with pytest.raises(ValueError, match="post-match"):
        assert_candidate_valid({
            "mode": "pre_match",
            "post_match_feature_columns": ["home_score"],
        })


def test_evo_dev_direct_prediction_rejected() -> None:
    report = validate_candidate({"prediction_layer": "evo_dev"})

    assert report.valid is False
    assert any("must not predict matches directly" in reason for reason in report.reasons)

