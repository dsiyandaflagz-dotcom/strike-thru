from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


def train_goal_model(features: pd.DataFrame) -> tuple[LinearRegression, list[str]]:
    model = LinearRegression()
    training = features.dropna(subset=["home_elo_diff", "home_form_diff", "home_goals", "away_goals"])
    X = training[["home_elo_diff", "home_form_diff"]].copy()
    y = training[["home_goals", "away_goals"]]
    model.fit(X, y)
    return model, ["home_elo_diff", "home_form_diff"]


def predict_goal_expectations(features: pd.DataFrame, model: LinearRegression, feature_columns: list[str]) -> tuple[np.ndarray, np.ndarray]:
    goals = model.predict(features[feature_columns])
    home_goals = np.asarray(goals[:, 0])
    away_goals = np.asarray(goals[:, 1])
    return np.maximum(home_goals, 0.0), np.maximum(away_goals, 0.0)
