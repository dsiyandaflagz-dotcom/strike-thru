import importlib

import pandas as pd

from src.llm.client import explain_with_llm_or_fallback


PLACEHOLDER_MODULES = [
    "src.player_ratings.placeholder",
    "src.events.placeholder",
    "src.momentum.placeholder",
    "src.positioning.placeholder",
    "src.player_value.placeholder",
    "src.player_chemistry.placeholder",
    "src.sequence_credit.placeholder",
    "src.substitutions.placeholder",
    "src.news_context.placeholder",
    "src.coach_strategy.placeholder",
    "src.credit_engine.placeholder",
    "src.explanations.placeholder",
    "src.llm.placeholder",
    "src.api.placeholder",
    "src.learning.placeholder",
    "src.evo_dev.placeholder",
    "src.evo_devo.placeholder",
]


LEGACY_PLACEHOLDER_FUNCTIONS = [
    ("src.player_chemistry.pass_networks", "get_pass_network_placeholder"),
    ("src.player_chemistry.player_profiles", "get_player_profile_placeholder"),
    ("src.player_chemistry.chemistry_features", "get_chemistry_placeholder"),
    ("src.sequence_credit.possession_chains", "get_possession_chain_placeholder"),
    ("src.sequence_credit.chance_chain_credit", "get_chance_chain_credit_placeholder"),
    ("src.substitutions.substitution_features", "get_substitution_features_placeholder"),
    ("src.substitutions.substitution_impact", "get_substitution_impact_placeholder"),
    ("src.substitutions.substitution_strategy", "get_substitution_strategy_placeholder"),
    ("src.news_context.news_features", "get_news_features_placeholder"),
    ("src.coach_strategy.coach_profiles", "get_coach_profile_placeholder"),
    ("src.credit_engine.credit_scores", "get_credit_scores_placeholder"),
    ("src.credit_engine.match_report", "get_match_report_placeholder"),
]


def test_advanced_placeholder_modules_import_and_warn() -> None:
    for module_name in PLACEHOLDER_MODULES:
        module = importlib.import_module(module_name)
        status = module.get_placeholder_status()
        frame = module.get_placeholder_frame()

        assert status["enabled"] is False
        assert "missing_data_warning" in status
        assert "required_data" in status
        assert isinstance(frame, pd.DataFrame)
        assert len(frame) == 1


def test_legacy_placeholders_return_structured_warnings() -> None:
    for module_name, function_name in LEGACY_PLACEHOLDER_FUNCTIONS:
        module = importlib.import_module(module_name)
        frame = getattr(module, function_name)()

        assert isinstance(frame, pd.DataFrame)
        assert "missing_data_warning" in frame.columns
        assert bool(frame.iloc[0]["enabled"]) is False


def test_placeholders_do_not_fake_advanced_signals() -> None:
    fake_signal_columns = {
        "momentum_score",
        "chemistry_score",
        "player_value",
        "coach_strategy_score",
        "news_signal",
        "positioning_score",
    }

    for module_name in PLACEHOLDER_MODULES:
        module = importlib.import_module(module_name)
        frame = module.get_placeholder_frame()
        assert fake_signal_columns.isdisjoint(set(frame.columns))


def test_llm_placeholder_uses_rule_based_fallback() -> None:
    result = explain_with_llm_or_fallback("Explain this prediction.")

    assert result["used_llm"] is False
    assert result["fallback_mode"] == "rule_based"
    assert "missing_data_warning" in result
