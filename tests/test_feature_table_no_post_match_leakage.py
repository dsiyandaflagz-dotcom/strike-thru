import pandas as pd

from src.ratings.elo_config import EloConfig
from src.ratings.elo_engine import calculate_elo_history
from src.features.team_form import calculate_team_form_features
from src.features.build_feature_table import MODEL_FEATURE_COLUMNS, build_feature_table


def test_feature_table_does_not_use_current_match_score_as_features() -> None:
    matches = pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_team": "Team A",
            "away_team": "Team B",
            "home_score": 9,
            "away_score": 0,
            "competition": "final",
            "country": "Country Y",
            "neutral": 0,
        },
        {
            "match_id": 2,
            "date": "2024-01-08",
            "home_team_id": 2,
            "away_team_id": 1,
            "home_team": "Team B",
            "away_team": "Team A",
            "home_score": 0,
            "away_score": 0,
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
        },
    ])
    ratings = calculate_elo_history(matches, EloConfig())
    forms = calculate_team_form_features(matches)

    features = build_feature_table(matches, ratings, forms)
    first = features[features["match_id"] == 1].iloc[0]
    second = features[features["match_id"] == 2].iloc[0]

    assert first["home_score"] == 9
    assert first["home_last_5_goals_for"] == 0.0
    assert first["home_last_5_points_per_game"] == 1.0
    assert first["home_recent_elo_change"] == 0.0
    assert second["away_last_5_goals_for"] == 9.0
    assert second["away_recent_elo_change"] != 0.0


def test_model_feature_columns_do_not_include_target_or_post_match_columns() -> None:
    forbidden = {
        "home_score",
        "away_score",
        "result_label",
        "home_win",
        "draw",
        "away_win",
        "post_match_elo",
        "home_post_match_elo",
        "away_post_match_elo",
        "shots",
        "possession",
        "xg",
        "cards",
        "substitutions",
        "events",
    }

    assert forbidden.isdisjoint(MODEL_FEATURE_COLUMNS)
