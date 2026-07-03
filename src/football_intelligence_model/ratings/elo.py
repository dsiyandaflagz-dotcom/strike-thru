from __future__ import annotations

import pandas as pd


def _goal_difference_multiplier(goal_difference: int, cap: float) -> float:
    if goal_difference <= 1:
        return 1.0
    return min(1.0 + (goal_difference - 1) * 0.25, cap)


def calculate_elo_ratings(
    matches: pd.DataFrame,
    initial_rating: float = 1500.0,
    k_factor: float = 30.0,
    home_advantage: float = 60.0,
    neutral_home_advantage: float = 0.0,
    max_goal_difference_multiplier: float = 1.75,
) -> pd.DataFrame:
    """Compute pre-match Elo ratings and update ratings only after each match."""
    ratings = {
        team: initial_rating
        for team in set(matches["home_team"].tolist() + matches["away_team"].tolist())
    }

    rows = []
    for _, match in matches.sort_values("date").iterrows():
        home = match["home_team"]
        away = match["away_team"]
        home_goals = match["home_goals"]
        away_goals = match["away_goals"]
        neutral = bool(match.get("neutral", False))

        home_rating = ratings[home]
        away_rating = ratings[away]
        advantage = neutral_home_advantage if neutral else home_advantage
        expected_home = 1 / (1 + 10 ** ((away_rating - home_rating - advantage) / 400))
        expected_away = 1 - expected_home

        rows.append({
            "date": match["date"],
            "home_team": home,
            "away_team": away,
            "home_elo": home_rating,
            "away_elo": away_rating,
            "expected_home_elo": expected_home,
            "expected_away_elo": expected_away,
        })

        if pd.isna(home_goals) or pd.isna(away_goals):
            continue

        if home_goals > away_goals:
            home_result, away_result = 1.0, 0.0
        elif home_goals < away_goals:
            home_result, away_result = 0.0, 1.0
        else:
            home_result, away_result = 0.5, 0.5

        multiplier = _goal_difference_multiplier(
            abs(int(home_goals) - int(away_goals)),
            max_goal_difference_multiplier,
        )
        ratings[home] = home_rating + k_factor * multiplier * (home_result - expected_home)
        ratings[away] = away_rating + k_factor * multiplier * (away_result - expected_away)

    return pd.DataFrame(rows)
