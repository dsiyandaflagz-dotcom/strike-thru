from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from ..database.db import read_table
from ..evaluation.metrics import CLASS_LABELS, model_evaluation_summary
from ..features.build_feature_table import MODEL_FEATURE_COLUMNS, generate_feature_table


TARGET_COLUMNS = {"result_label", "home_win", "draw", "away_win", "home_score", "away_score"}


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", "data/processed/football_intelligence.sqlite3"))


def get_models_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("models_dir", "models"))


def get_reports_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("reports_dir", "reports"))


def select_feature_columns(df: pd.DataFrame) -> list[str]:
    columns = [column for column in MODEL_FEATURE_COLUMNS if column in df.columns]
    forbidden = TARGET_COLUMNS | {"match_id", "date", "home_team", "away_team", "competition", "country", "created_at"}
    leaked = sorted(set(columns).intersection(forbidden))
    if leaked:
        raise ValueError(f"Target or identity columns cannot be model features: {leaked}")
    return columns


def date_based_split(df: pd.DataFrame, test_fraction: float = 0.2) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = df.sort_values(["date", "match_id"]).reset_index(drop=True)
    if len(ordered) < 2:
        return ordered.copy(), ordered.copy()
    test_size = max(1, int(round(len(ordered) * test_fraction)))
    split_index = max(1, len(ordered) - test_size)
    return ordered.iloc[:split_index].copy(), ordered.iloc[split_index:].copy()


def _probabilities_for_all_classes(model: Any, X: pd.DataFrame) -> np.ndarray:
    raw = model.predict_proba(X)
    probs = np.zeros((len(X), len(CLASS_LABELS)))
    for idx, klass in enumerate(model.classes_):
        probs[:, CLASS_LABELS.index(int(klass))] = raw[:, idx]
    return probs


def _build_classifier(y_train: pd.Series, random_seed: int) -> Any:
    if y_train.nunique() < 2:
        return DummyClassifier(strategy="most_frequent")

    for module_name, class_name in [
        ("lightgbm", "LGBMClassifier"),
        ("xgboost", "XGBClassifier"),
    ]:
        try:
            module = __import__(module_name)
            cls = getattr(module, class_name)
            if module_name == "xgboost":
                return cls(eval_metric="mlogloss", random_state=random_seed)
            return cls(random_state=random_seed)
        except Exception:
            continue

    if len(y_train) >= 20:
        return HistGradientBoostingClassifier(random_state=random_seed)
    if y_train.nunique() >= 2 and len(y_train) >= 3:
        return LogisticRegression(max_iter=1000)
    return RandomForestClassifier(n_estimators=100, random_state=random_seed)


def train_result_model(feature_rows: pd.DataFrame, random_seed: int = 42) -> dict[str, Any]:
    df = feature_rows.dropna(subset=["date", "result_label"]).copy()
    feature_columns = select_feature_columns(df)
    for column in feature_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)

    train_df, test_df = date_based_split(df)
    X_train = train_df[feature_columns]
    y_train = train_df["result_label"].astype(int)
    X_test = test_df[feature_columns]
    y_test = test_df["result_label"].astype(int)
    model = _build_classifier(y_train, random_seed)
    model.fit(X_train, y_train)
    probabilities = _probabilities_for_all_classes(model, X_test)
    report = model_evaluation_summary(y_test, probabilities, model.__class__.__name__)
    report.update({
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "feature_columns": feature_columns,
        "split": "date_based",
    })
    return {"model": model, "feature_columns": feature_columns, "evaluation": report}


def run_training(config_path: str | Path = "configs/default.yaml") -> dict[str, Any]:
    config = load_config(config_path)
    db_path = get_database_path(config)
    try:
        feature_rows = read_table(db_path, "feature_rows")
    except Exception:
        feature_rows = pd.DataFrame()
    if feature_rows.empty:
        feature_rows = generate_feature_table(db_path, config.get("processed_feature_path", "data/processed/feature_rows.csv"), config)

    result = train_result_model(feature_rows, int(config.get("random_seed", 42)))
    models_dir = get_models_dir(config)
    reports_dir = get_reports_dir(config)
    models_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(result["model"], models_dir / "result_model.joblib")
    (models_dir / "result_model_features.json").write_text(json.dumps(result["feature_columns"], indent=2), encoding="utf-8")
    (reports_dir / "result_model_evaluation.json").write_text(json.dumps(result["evaluation"], indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Train result model")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    result = run_training(args.config)
    print(f"Trained result model with {len(result['feature_columns'])} features.")


if __name__ == "__main__":
    main()
