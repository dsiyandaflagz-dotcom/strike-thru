from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
import yaml
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from ..database.db import read_table
from ..features.build_feature_table import MODEL_FEATURE_COLUMNS, generate_feature_table
from .train_result_model import date_based_split, get_database_path, get_models_dir, get_reports_dir, load_config, select_feature_columns


def _build_regressor(y_train: pd.Series, random_seed: int) -> Any:
    if len(y_train) < 2 or y_train.nunique() < 2:
        return DummyRegressor(strategy="mean")
    if len(y_train) >= 20:
        return HistGradientBoostingRegressor(random_state=random_seed)
    try:
        return PoissonRegressor(alpha=0.01, max_iter=1000)
    except Exception:
        return RandomForestRegressor(n_estimators=100, random_state=random_seed)


def _evaluate_regression(y_true: pd.Series, y_pred) -> dict[str, float]:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": float(mean_squared_error(y_true, y_pred)),
    }


def train_goal_models(feature_rows: pd.DataFrame, random_seed: int = 42) -> dict[str, Any]:
    df = feature_rows.dropna(subset=["date", "home_score", "away_score"]).copy()
    feature_columns = select_feature_columns(df)
    for column in feature_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)

    train_df, test_df = date_based_split(df)
    X_train = train_df[feature_columns]
    X_test = test_df[feature_columns]
    home_y = train_df["home_score"].astype(float)
    away_y = train_df["away_score"].astype(float)
    home_model = _build_regressor(home_y, random_seed)
    away_model = _build_regressor(away_y, random_seed)
    home_model.fit(X_train, home_y)
    away_model.fit(X_train, away_y)
    home_pred = pd.Series(home_model.predict(X_test)).clip(lower=0)
    away_pred = pd.Series(away_model.predict(X_test)).clip(lower=0)
    evaluation = {
        "home_goal_model": _evaluate_regression(test_df["home_score"].astype(float), home_pred),
        "away_goal_model": _evaluate_regression(test_df["away_score"].astype(float), away_pred),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "feature_columns": feature_columns,
        "split": "date_based",
    }
    return {
        "home_model": home_model,
        "away_model": away_model,
        "feature_columns": feature_columns,
        "evaluation": evaluation,
    }


def run_training(config_path: str | Path = "configs/default.yaml") -> dict[str, Any]:
    config = load_config(config_path)
    db_path = get_database_path(config)
    try:
        feature_rows = read_table(db_path, "feature_rows")
    except Exception:
        feature_rows = pd.DataFrame()
    if feature_rows.empty:
        feature_rows = generate_feature_table(db_path, config.get("processed_feature_path", "data/processed/feature_rows.csv"), config)

    result = train_goal_models(feature_rows, int(config.get("random_seed", 42)))
    models_dir = get_models_dir(config)
    reports_dir = get_reports_dir(config)
    models_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(result["home_model"], models_dir / "home_goal_model.joblib")
    joblib.dump(result["away_model"], models_dir / "away_goal_model.joblib")
    (models_dir / "goal_model_features.json").write_text(json.dumps(result["feature_columns"], indent=2), encoding="utf-8")
    (reports_dir / "goal_model_evaluation.json").write_text(json.dumps(result["evaluation"], indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Train goal models")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    result = run_training(args.config)
    print(f"Trained goal models with {len(result['feature_columns'])} features.")


if __name__ == "__main__":
    main()
