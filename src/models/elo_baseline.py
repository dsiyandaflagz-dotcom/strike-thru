from __future__ import annotations

import math


def elo_baseline_probabilities(elo_difference: float) -> dict[str, float]:
    """Convert Elo difference into rough home/draw/away probabilities."""
    home_strength = 1 / (1 + 10 ** (-elo_difference / 400))
    draw_prob = max(0.18, 0.30 - min(abs(elo_difference), 400) / 4000)
    non_draw = 1.0 - draw_prob
    home_win = non_draw * home_strength
    away_win = non_draw * (1.0 - home_strength)
    total = home_win + draw_prob + away_win
    return {
        "home_win": float(home_win / total),
        "draw": float(draw_prob / total),
        "away_win": float(away_win / total),
    }


def elo_probability_vector(elo_difference: float) -> list[float]:
    probs = elo_baseline_probabilities(elo_difference)
    values = [probs["away_win"], probs["draw"], probs["home_win"]]
    if not all(math.isfinite(value) for value in values):
        return [1 / 3, 1 / 3, 1 / 3]
    return values
