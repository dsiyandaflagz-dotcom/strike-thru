from pathlib import Path

import pandas as pd

from football_intelligence_model.data_ingestion.csv_ingestion import load_matches_csv
from football_intelligence_model.database.sqlite_store import write_matches_to_sqlite
from football_intelligence_model.entity_resolution.team_normalizer import TeamNormalizer
from football_intelligence_model.features.feature_table import build_feature_table
from football_intelligence_model.models.classification_model import train_outcome_model
from football_intelligence_model.models.goal_model import train_goal_model, predict_goal_expectations
from football_intelligence_model.credit_engine.explanations import build_explanation


def test_end_to_end_pipeline(tmp_path: Path) -> None:
    csv_path = tmp_path / "matches.csv"
    pd.DataFrame([
        {"date": "2024-01-01", "home_team": "Team A",
            "away_team": "Team B", "home_goals": 2, "away_goals": 1},
        {"date": "2024-01-08", "home_team": "Team B",
            "away_team": "Team A", "home_goals": 0, "away_goals": 1},
        {"date": "2024-01-15", "home_team": "Team A",
            "away_team": "Team B", "home_goals": 1, "away_goals": 1},
    ]).to_csv(csv_path, index=False)

    matches = load_matches_csv(csv_path)
    write_matches_to_sqlite(matches, tmp_path / "matches.sqlite")
    normalizer = TeamNormalizer()
    features = build_feature_table(matches, normalizer)

    assert not features.empty
    assert {"home_elo_diff", "home_form_diff",
            "result"}.issubset(features.columns)

    outcome_model = train_outcome_model(features)
    assert outcome_model.model is not None

    goal_model, feature_columns = train_goal_model(features)
    home_goals, away_goals = predict_goal_expectations(
        features, goal_model, feature_columns)
    assert len(home_goals) == len(features)
    assert len(away_goals) == len(features)

    explanation = build_explanation(features)
    assert isinstance(explanation, str)
