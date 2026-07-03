import pandas as pd

from football_intelligence_model.features.feature_table import build_feature_table


def test_feature_table_uses_pre_match_elo_and_correct_result_classes() -> None:
    matches = pd.DataFrame([
        {
            "date": "2024-01-01",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_goals": 2,
            "away_goals": 1,
            "neutral": 0,
        },
        {
            "date": "2024-01-08",
            "home_team": "Team B",
            "away_team": "Team A",
            "home_goals": 0,
            "away_goals": 0,
            "neutral": 0,
        },
        {
            "date": "2024-01-15",
            "home_team": "Team A",
            "away_team": "Team B",
            "home_goals": 0,
            "away_goals": 1,
            "neutral": 0,
        },
    ])

    features = build_feature_table(matches)

    assert features.loc[0, "home_elo_diff"] == 0
    assert features["result"].tolist() == [2, 1, 0]
