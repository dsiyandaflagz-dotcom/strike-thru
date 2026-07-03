from __future__ import annotations

from dataclasses import dataclass
from math import exp, factorial

import numpy as np


@dataclass(frozen=True)
class ScorelinePrediction:
    matrix: np.ndarray
    most_likely_score: tuple[int, int]
    home_win_probability: float
    draw_probability: float
    away_win_probability: float


def _poisson_prob(lam: float, goals: int) -> float:
    lam = max(float(lam), 1e-9)
    return exp(-lam) * (lam ** goals) / factorial(goals)


def scoreline_probability_matrix(expected_home_goals: float, expected_away_goals: float, max_goals: int = 6) -> np.ndarray:
    home_probs = np.array([_poisson_prob(expected_home_goals, goals) for goals in range(max_goals + 1)])
    away_probs = np.array([_poisson_prob(expected_away_goals, goals) for goals in range(max_goals + 1)])
    matrix = np.outer(home_probs, away_probs)
    total = matrix.sum()
    return matrix / total if total > 0 else matrix


def predict_scoreline(expected_home_goals: float, expected_away_goals: float, max_goals: int = 6) -> ScorelinePrediction:
    matrix = scoreline_probability_matrix(expected_home_goals, expected_away_goals, max_goals)
    index = np.unravel_index(np.argmax(matrix), matrix.shape)
    home_win = float(np.tril(matrix, -1).sum())
    draw = float(np.trace(matrix))
    away_win = float(np.triu(matrix, 1).sum())
    return ScorelinePrediction(
        matrix=matrix,
        most_likely_score=(int(index[0]), int(index[1])),
        home_win_probability=home_win,
        draw_probability=draw,
        away_win_probability=away_win,
    )
