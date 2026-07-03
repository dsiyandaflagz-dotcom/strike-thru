from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


RANDOM_BASELINE = "random_baseline"
BO = "bo"
NICHE_BO = "niche_bo"
EVO_DEV_NO_BO = "evo_dev_no_bo"
EVO_DEV_DELAYED_BO = "evo_dev_delayed_bo"

SUPPORTED_OPTIMIZER_MODES = (
    RANDOM_BASELINE,
    BO,
    NICHE_BO,
    EVO_DEV_NO_BO,
    EVO_DEV_DELAYED_BO,
)

DEFAULT_OPTIMIZER_MODE = EVO_DEV_DELAYED_BO

OPTIMIZER_MODE_ALIASES = {
    "random-baseline": RANDOM_BASELINE,
    "random_baseline": RANDOM_BASELINE,
    "bo": BO,
    "niche-bo": NICHE_BO,
    "niche_bo": NICHE_BO,
    "evo-dev": EVO_DEV_NO_BO,
    "evo_dev": EVO_DEV_NO_BO,
    "evo-dev-no-bo": EVO_DEV_NO_BO,
    "evo_dev_no_bo": EVO_DEV_NO_BO,
    "evo-dev-delayed-bo": EVO_DEV_DELAYED_BO,
    "evo_dev_delayed_bo": EVO_DEV_DELAYED_BO,
}


@dataclass(frozen=True)
class BOReadiness:
    ready: bool
    reason: str
    fallback_mode: str = EVO_DEV_NO_BO


def get_default_optimizer_mode(config: Mapping[str, Any] | None = None) -> str:
    if not config:
        return DEFAULT_OPTIMIZER_MODE
    return normalize_optimizer_mode(str(config.get("default_optimizer", DEFAULT_OPTIMIZER_MODE)))


def normalize_optimizer_mode(mode: str) -> str:
    normalized = OPTIMIZER_MODE_ALIASES.get(mode)
    if normalized is None:
        normalized = OPTIMIZER_MODE_ALIASES.get(mode.lower().replace(" ", "-"))
    if normalized is None:
        raise ValueError(f"Unsupported optimizer mode: {mode}")
    return normalized


def validate_optimizer_mode(mode: str) -> str:
    return normalize_optimizer_mode(mode)


def should_use_bo(
    mode: str,
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
    stagnation_state: Mapping[str, Any] | None,
) -> BOReadiness:
    mode = validate_optimizer_mode(mode)
    cfg = config or {}
    if mode == EVO_DEV_NO_BO or mode == RANDOM_BASELINE:
        return BOReadiness(False, "optimizer_mode_does_not_use_bo")
    if mode in {BO, NICHE_BO}:
        return BOReadiness(True, "bo_mode_explicitly_configured")

    valid_evaluations = _count_valid_evaluations(history)
    generations_completed = int(cfg.get("generations_completed", 0) or 0)
    stagnation_generations = int((stagnation_state or {}).get("champion_stagnation_generations", 0) or 0)

    valid_threshold = int(cfg.get("bo_activation_valid_evaluations", cfg.get("valid_evaluations", 50)) or 50)
    generation_threshold = int(cfg.get("bo_activation_generations", cfg.get("generations_completed_threshold", 5)) or 5)
    stagnation_threshold = int(
        cfg.get("bo_activation_stagnation_generations", cfg.get("champion_stagnation_generations", 3)) or 3
    )

    if valid_evaluations >= valid_threshold:
        return BOReadiness(True, "valid_evaluations_threshold_reached")
    if generations_completed >= generation_threshold:
        return BOReadiness(True, "generations_completed_threshold_reached")
    if stagnation_generations >= stagnation_threshold:
        return BOReadiness(True, "champion_stagnation_threshold_reached")
    return BOReadiness(False, "bo_activation_thresholds_not_met")


def _count_valid_evaluations(history: Mapping[str, Any] | list[Mapping[str, Any]] | None) -> int:
    if history is None:
        return 0
    if isinstance(history, Mapping):
        if "valid_evaluations" in history:
            return int(history.get("valid_evaluations", 0) or 0)
        rows = history.get("rows", [])
        if isinstance(rows, list):
            return sum(1 for row in rows if bool(row.get("valid", row.get("accepted", True))))
        return 0
    return sum(1 for row in history if bool(row.get("valid", row.get("accepted", True))))
