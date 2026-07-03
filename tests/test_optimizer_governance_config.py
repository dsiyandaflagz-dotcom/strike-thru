import yaml


def test_optimizer_governance_config_contains_bootstrap_and_guarded_mature_modes() -> None:
    config = yaml.safe_load(open("configs/default.yaml", "r", encoding="utf-8"))

    assert config["production_bootstrap_optimizer"] == "evo_dev_no_bo"
    assert config["guarded_mature_optimizer_candidate"] == "evo_dev_delayed_bo"
    assert config["evo_dev_delayed_bo_requires_corrected_benchmark_gate"] is True
    assert config["default_optimizer"] == "evo_dev_delayed_bo"
    assert config["evo_dev"]["production_bootstrap_optimizer"] == "evo_dev_no_bo"
    assert config["evo_dev"]["guarded_mature_optimizer_candidate"] == "evo_dev_delayed_bo"

