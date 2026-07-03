import importlib
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_prompt_scaffold_folders_exist() -> None:
    required = [
        "data/raw",
        "data/interim",
        "data/processed",
        "data/external",
        "data/archive",
        "cache",
        "src/api",
        "src/data_ingestion",
        "src/database",
        "src/entity_resolution",
        "src/ratings",
        "src/player_ratings",
        "src/features",
        "src/models",
        "src/evaluation",
        "src/dashboard",
        "src/learning",
        "src/evo_dev",
        "src/evo_devo",
        "src/events",
        "src/momentum",
        "src/positioning",
        "src/player_value",
        "src/player_chemistry",
        "src/sequence_credit",
        "src/substitutions",
        "src/news_context",
        "src/coach_strategy",
        "src/credit_engine",
        "src/explanations",
        "src/llm",
        "tests",
        "configs",
        "notebooks",
        "reports",
        "models",
        "mobile_app",
    ]

    missing = [folder for folder in required if not (ROOT / folder).is_dir()]
    assert missing == []
    assert (ROOT / "reports/data_coverage_notes.md").is_file()


def test_default_config_loads_required_sections() -> None:
    config = yaml.safe_load((ROOT / "configs/default.yaml").read_text(encoding="utf-8"))

    for key in [
        "database_path",
        "raw_matches_path",
        "models_dir",
        "reports_dir",
        "cache_dir",
        "random_seed",
        "team_elo",
        "player_elo",
        "rolling_windows",
        "monte_carlo",
        "walk_forward",
        "manager_change_features",
        "validation_thresholds",
        "model_registry",
        "validation_split",
        "champion_challenger",
        "evo_dev",
        "evo_devo",
        "map_elites",
        "novelty",
        "alps",
        "complexity_penalty",
        "missing_data_warnings",
        "momentum",
        "positioning",
        "player_value",
        "news_injury",
        "llm",
    ]:
        assert key in config
    assert config["llm"]["enabled"] is False
    assert config["evo_dev"]["may_predict_matches_directly"] is False
    assert "feature_rows" in config["evo_dev"]["protected_hubs"]


def test_data_source_and_player_alias_configs_load() -> None:
    data_sources = yaml.safe_load((ROOT / "configs/data_sources.yaml").read_text(encoding="utf-8"))
    player_aliases = yaml.safe_load((ROOT / "configs/player_aliases.yaml").read_text(encoding="utf-8"))

    assert data_sources["free_data_only"] is True
    assert data_sources["allow_odds_sources"] is False
    match_source = data_sources["sources"]["matches"][0]
    assert {"license", "provenance", "access_method"}.issubset(match_source)
    assert "odds" in data_sources["blocked_source_types"]
    assert data_sources["official_api_policy"]["require_environment_api_keys"] is True
    assert isinstance(player_aliases["aliases"], list)


def test_all_src_packages_import() -> None:
    packages = [
        "src.api",
        "src.data_ingestion",
        "src.database",
        "src.entity_resolution",
        "src.ratings",
        "src.player_ratings",
        "src.features",
        "src.models",
        "src.evaluation",
        "src.dashboard",
        "src.learning",
        "src.evo_dev",
        "src.evo_devo",
        "src.events",
        "src.momentum",
        "src.positioning",
        "src.player_value",
        "src.player_chemistry",
        "src.sequence_credit",
        "src.substitutions",
        "src.news_context",
        "src.coach_strategy",
        "src.credit_engine",
        "src.explanations",
        "src.llm",
    ]

    for package in packages:
        assert importlib.import_module(package)


def test_optional_packages_documented_but_not_required() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    optional = {"lightgbm", "xgboost", "catboost", "shap", "socceraction", "kloppy"}

    for package in optional:
        assert f"`{package}`" in readme
        assert package not in requirements
