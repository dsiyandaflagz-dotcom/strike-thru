from __future__ import annotations

import numpy as np


def simulate_scoreline(lambda_home: float, lambda_away: float, n_simulations: int = 2000) -> list[tuple[int, int]]:
    """Use a Poisson approximation to simulate scorelines."""
    home_goals = np.random.poisson(lam=lambda_home, size=n_simulations)
    away_goals = np.random.poisson(lam=lambda_away, size=n_simulations)
    return list(zip(home_goals.tolist(), away_goals.tolist()))
