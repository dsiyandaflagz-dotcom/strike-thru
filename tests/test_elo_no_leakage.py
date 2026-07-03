import pandas as pd

from src.ratings.elo_config import EloConfig
from src.ratings.elo_engine import calculate_elo_history


def test_match_result_does_not_affect_its_own_pre_match_elo() -> None:
    matches = pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 7,
            "away_score": 0,
            "competition": "final",
            "neutral": 0,
        },
        {
            "match_id": 2,
            "date": "2024-01-08",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 0,
            "away_score": 0,
            "competition": "league",
            "neutral": 0,
        },
    ])

    history = calculate_elo_history(matches, EloConfig())
    first_match = history[history["match_id"] == 1]
    second_match = history[history["match_id"] == 2]

    assert first_match["pre_match_elo"].tolist() == [1500, 1500]
    assert first_match.iloc[0]["goal_difference_multiplier"] == 1.75
    assert second_match.iloc[0]["pre_match_elo"] == first_match.iloc[0]["post_match_elo"]
    assert second_match.iloc[1]["pre_match_elo"] == first_match.iloc[1]["post_match_elo"]
