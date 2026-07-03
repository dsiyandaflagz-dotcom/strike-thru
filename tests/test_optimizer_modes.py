import pytest

from src.evo_dev.optimizer_modes import (
    BO,
    EVO_DEV_DELAYED_BO,
    EVO_DEV_NO_BO,
    NICHE_BO,
    RANDOM_BASELINE,
    get_default_optimizer_mode,
    validate_optimizer_mode,
)
from src.evo_dev.system_genome import default_system_genome


def test_default_optimizer_is_evo_dev_delayed_bo() -> None:
    assert get_default_optimizer_mode() == EVO_DEV_DELAYED_BO
    assert default_system_genome().optimizer_mode == EVO_DEV_DELAYED_BO


def test_supported_optimizer_modes_validate() -> None:
    for mode in [RANDOM_BASELINE, BO, NICHE_BO, EVO_DEV_NO_BO, EVO_DEV_DELAYED_BO]:
        assert validate_optimizer_mode(mode) == mode


def test_unknown_optimizer_mode_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unsupported optimizer mode"):
        validate_optimizer_mode("bo_bypasses_everything")


def test_genome_contains_bo_policy_fields() -> None:
    genome = default_system_genome()

    assert "bo_activation_policy" in genome.to_dict()
    assert genome.bo_activation_policy["valid_evaluations"] == 50
    assert genome.bo_candidate_selector_enabled is True
    assert genome.niche_bo_config["benchmark_backup_only"] is True
