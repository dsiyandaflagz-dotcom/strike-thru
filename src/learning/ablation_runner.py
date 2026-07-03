from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema
from ..evaluation.metrics import accuracy, brier_score, log_loss


ABLATION_GROUPS = {
    "elo_only": ["home_pre_match_elo", "away_pre_match_elo", "elo_difference"],
    "elo_plus_form": [
        "home_pre_match_elo",
        "away_pre_match_elo",
        "elo_difference",
        "home_last_5_points_per_game",
        "away_last_5_points_per_game",
        "home_last_10_points_per_game",
        "away_last_10_points_per_game",
    ],
    "elo_plus_form_plus_venue": [
        "home_pre_match_elo",
        "away_pre_match_elo",
        "elo_difference",
        "home_last_5_points_per_game",
        "away_last_5_points_per_game",
        "home_last_10_points_per_game",
        "away_last_10_points_per_game",
        "home_advantage_applies",
        "neutral",
    ],
    "elo_plus_form_plus_manager_change": [
        "home_pre_match_elo",
        "away_pre_match_elo",
        "elo_difference",
        "home_last_5_points_per_game",
        "away_last_5_points_per_game",
        "home_manager_change_days",
        "away_manager_change_days",
        "home_manager_change_known",
        "away_manager_change_known",
    ],
    "elo_plus_form_plus_venue_plus_manager_change": [
        "home_pre_match_elo",
        "away_pre_match_elo",
        "elo_difference",
        "home_last_5_points_per_game",
        "away_last_5_points_per_game",
        "home_last_10_points_per_game",
        "away_last_10_points_per_game",
        "home_advantage_applies",
        "neutral",
        "home_manager_change_days",
        "away_manager_change_days",
        "home_manager_change_known",
        "away_manager_change_known",
    ],
}


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def get_reports_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("reports_dir", "reports"))


def _date_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = df.copy()
    ordered["date"] = pd.to_datetime(ordered["date"], errors="raise")
    ordered = ordered.sort_values(["date", "match_id"]).reset_index(drop=True)
    if len(ordered) < 2:
        return ordered, ordered
    split_index = max(1, int(len(ordered) * 0.75))
    return ordered.iloc[:split_index].copy(), ordered.iloc[split_index:].copy()


def _probabilities_for_labels(model, X: pd.DataFrame) -> np.ndarray:
    raw = model.predict_proba(X)
    probs = np.zeros((len(X), 3), dtype=float)
    for index, klass in enumerate(model.classes_):
        probs[:, int(klass)] = raw[:, index]
    probs = np.clip(probs, 1e-9, 1.0)
    return probs / probs.sum(axis=1, keepdims=True)


def _evaluate_group(feature_rows: pd.DataFrame, group_name: str, columns: list[str]) -> dict[str, Any]:
    available = [column for column in columns if column in feature_rows.columns]
    if not available:
        return {
            "feature_group": group_name,
            "status": "missing_features",
            "rows": int(len(feature_rows)),
            "feature_count": 0,
            "accuracy": None,
            "log_loss": None,
            "brier_score": None,
            "warning": "No requested feature columns exist.",
        }
    df = feature_rows.dropna(subset=["date", "result_label"]).copy()
    if df.empty:
        return {
            "feature_group": group_name,
            "status": "no_rows",
            "rows": 0,
            "feature_count": len(available),
            "accuracy": None,
            "log_loss": None,
            "brier_score": None,
            "warning": "No feature rows available.",
        }
    for column in available:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)
    train, test = _date_split(df)
    X_train = train[available]
    y_train = train["result_label"].astype(int)
    X_test = test[available]
    y_test = test["result_label"].astype(int)
    model = DummyClassifier(strategy="most_frequent") if y_train.nunique() < 2 or len(train) < 4 else LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)
    probs = _probabilities_for_labels(model, X_test)
    pred = probs.argmax(axis=1)
    return {
        "feature_group": group_name,
        "status": "evaluated",
        "rows": int(len(df)),
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "feature_count": int(len(available)),
        "accuracy": accuracy(y_test, pred),
        "log_loss": log_loss(y_test, probs),
        "brier_score": brier_score(y_test, probs),
        "warning": "",
    }


def run_ablation(db_path: str | Path, reports_dir: str | Path = "reports", run_id: str = "ablation_mvp") -> pd.DataFrame:
    create_schema(db_path)
    feature_rows = safe_read_table(db_path, "feature_rows")
    rows = [_evaluate_group(feature_rows, group, columns) for group, columns in ABLATION_GROUPS.items()]
    rows.append({
        "feature_group": "advanced_modules_later",
        "status": "not_evaluated_missing_validated_data",
        "rows": int(len(feature_rows)),
        "train_rows": 0,
        "test_rows": 0,
        "feature_count": 0,
        "accuracy": None,
        "log_loss": None,
        "brier_score": None,
        "warning": "Advanced modules are excluded until real validated data exists.",
    })
    results = pd.DataFrame(rows)
    reports_path = Path(reports_dir)
    reports_path.mkdir(parents=True, exist_ok=True)
    results.to_csv(reports_path / "ablation_results.csv", index=False)
    _write_ablation_results(db_path, results, run_id)
    return results


def _write_ablation_results(db_path: str | Path, results: pd.DataFrame, run_id: str) -> None:
    metric_columns = ["accuracy", "log_loss", "brier_score"]
    rows = []
    created_at = pd.Timestamp.utcnow().isoformat()
    for _, row in results.iterrows():
        for metric in metric_columns:
            value = row.get(metric)
            if pd.isna(value):
                continue
            rows.append((run_id, row["feature_group"], metric, float(value), created_at))
    if not rows:
        return
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO ablation_results (run_id, feature_group, metric_name, metric_value, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MVP feature ablations")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    parser.add_argument("--run-id", default="ablation_mvp", help="Run identifier")
    args = parser.parse_args()
    config = load_config(args.config)
    results = run_ablation(get_database_path(config), get_reports_dir(config), args.run_id)
    print(f"Generated {len(results)} ablation rows.")


if __name__ == "__main__":
    main()

