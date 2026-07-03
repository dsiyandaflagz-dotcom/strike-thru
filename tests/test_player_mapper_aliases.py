from pathlib import Path

import yaml

from src.entity_resolution.player_mapper import load_player_aliases


def test_player_alias_config_loads_default() -> None:
    config = load_player_aliases("configs/player_aliases.yaml")

    assert "aliases" in config
    assert "manual_overrides" in config
    assert isinstance(config["aliases"], list)
    assert config["metadata"]["provider_coverage_claim"] == "none"


def test_player_alias_config_loads_custom_file(tmp_path: Path) -> None:
    path = tmp_path / "player_aliases.yaml"
    path.write_text(
        yaml.safe_dump({
            "aliases": [{"alias": "A. Player", "canonical_player_id": "p_1"}],
            "manual_overrides": [],
        }),
        encoding="utf-8",
    )

    config = load_player_aliases(path)

    assert config["aliases"][0]["canonical_player_id"] == "p_1"
    assert config["manual_overrides"] == []
