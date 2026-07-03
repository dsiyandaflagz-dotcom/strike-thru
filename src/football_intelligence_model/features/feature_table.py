from __future__ import annotations

import pandas as pd

from ..entity_resolution.team_normalizer import TeamNormalizer
from ..ratings.elo import calculate_elo_ratings
from .rolling_form import add_rolling_form_features


def build_feature_table(matches: pd.DataFrame, normalizer: TeamNormalizer | None = None) -> pd.DataFrame:
    """Build a basic pre-match feature table from historical match records."""
    df = matches.copy()
    if "home_goals" not in df.columns and "home_score" in df.columns:
        df["home_goals"] = df["home_score"]
    if "away_goals" not in df.columns and "away_score" in df.columns:
        df["away_goals"] = df["away_score"]

    if normalizer is None:
        normalizer = TeamNormalizer()

    df["home_team"] = df["home_team"].apply(normalizer.normalize)
    df["away_team"] = df["away_team"].apply(normalizer.normalize)

    df = add_rolling_form_features(df)
    elo = calculate_elo_ratings(df)
    df = df.merge(elo, on=["date", "home_team", "away_team"], how="left")
    df["home_elo_diff"] = df["home_elo"] - df["away_elo"]
    df["home_form_diff"] = df["home_form"] - df["away_form"]
    if "home_goals" in df.columns and "away_goals" in df.columns:
        df["result"] = 1
        df.loc[df["home_goals"] > df["away_goals"], "result"] = 2
        df.loc[df["home_goals"] < df["away_goals"], "result"] = 0
    else:
        df["home_goals"] = pd.NA
        df["away_goals"] = pd.NA
        df["result"] = pd.NA

    feature_columns = [
        "home_elo_diff",
        "home_form_diff",
        "home_goals",
        "away_goals",
        "result",
    ]
    return df[feature_columns].copy()
