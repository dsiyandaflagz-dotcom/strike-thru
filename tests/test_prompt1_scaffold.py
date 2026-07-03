import importlib
from pathlib import Path


def test_prompt1_required_folders_exist() -> None:
    root = Path(__file__).resolve().parents[1]
    required = [
        "data/raw",
        "data/interim",
        "data/processed",
        "data/external",
        "src/data_ingestion",
        "src/database",
        "src/entity_resolution",
        "src/ratings",
        "src/features",
        "src/models",
        "src/evaluation",
        "src/dashboard",
        "src/player_chemistry",
        "src/sequence_credit",
        "src/substitutions",
        "src/news_context",
        "src/coach_strategy",
        "src/credit_engine",
        "src/explanations",
        "src/llm",
        "configs",
        "notebooks",
        "reports",
        "models",
    ]

    missing = [path for path in required if not (root / path).is_dir()]
    assert missing == []


def test_placeholder_modules_import_safely() -> None:
    modules = [
        "src.player_chemistry.pass_networks",
        "src.player_chemistry.player_profiles",
        "src.player_chemistry.chemistry_features",
        "src.sequence_credit.possession_chains",
        "src.sequence_credit.chance_chain_credit",
        "src.substitutions.substitution_features",
        "src.substitutions.substitution_impact",
        "src.substitutions.substitution_strategy",
        "src.news_context.news_features",
        "src.coach_strategy.coach_profiles",
        "src.credit_engine.credit_scores",
        "src.credit_engine.match_report",
        "src.explanations.rule_based_explainer",
        "src.llm.client",
    ]

    for module_name in modules:
        assert importlib.import_module(module_name)
