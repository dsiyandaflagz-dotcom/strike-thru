from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


COMPETITION_WEIGHTS = {
    "friendly": 0.75,
    "league": 1.00,
    "domestic_cup": 1.05,
    "continental_club": 1.15,
    "qualifier": 1.20,
    "major_tournament_group": 1.30,
    "major_tournament_knockout": 1.50,
    "final": 1.75,
    "unknown": 1.00,
}


@dataclass(frozen=True)
class EloConfig:
    starting_rating: float = 1500.0
    k_factor: float = 30.0
    home_advantage: float = 60.0
    neutral_home_advantage: float = 0.0
    max_goal_difference_multiplier: float = 1.75
    competition_weights: Mapping[str, float] = field(default_factory=lambda: COMPETITION_WEIGHTS.copy())


def load_elo_config(raw: Mapping[str, object] | None = None) -> EloConfig:
    raw = raw or {}
    weights = COMPETITION_WEIGHTS.copy()
    weights.update(raw.get("competition_weights", {}) or {})
    return EloConfig(
        starting_rating=float(raw.get("starting_rating", 1500)),
        k_factor=float(raw.get("k_factor", 30)),
        home_advantage=float(raw.get("home_advantage", 60)),
        neutral_home_advantage=float(raw.get("neutral_home_advantage", 0)),
        max_goal_difference_multiplier=float(raw.get("max_goal_difference_multiplier", 1.75)),
        competition_weights=weights,
    )
