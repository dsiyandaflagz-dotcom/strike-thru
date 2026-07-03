from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml

from ..database.schema import create_schema
from .model_registry import ModelRegistryRecord, get_champion, promote_to_champion, register_model, registry_metrics
from .promotion_gates import evaluate_promotion
from .validation_splits import generate_validation_splits


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def run_retrain_pipeline(
    db_path: str | Path,
    challenger_metrics: dict[str, float] | None = None,
    *,
    model_name: str = "result_model",
    model_type: str = "classifier",
    artifact_path: str = "models/result_model.joblib",
    feature_schema_path: str = "models/result_model_features.json",
    walk_forward_backtest_id: str = "manual",
) -> dict[str, object]:
    """Register a challenger and promote only if promotion gates pass."""
    create_schema(db_path)
    generate_validation_splits(db_path)
    metrics = challenger_metrics or {
        "accuracy": 0.0,
        "log_loss": 999.0,
        "brier_score": 999.0,
        "calibration_error": 999.0,
        "draw_quality": 0.0,
        "data_coverage": 0.0,
        "missing_data_robustness": 0.0,
        "no_leakage": False,
        "complexity_penalty": 999.0,
        "max_complexity_penalty": 1.0,
    }
    version = f"challenger_{uuid4().hex[:10]}"
    record = ModelRegistryRecord(
        model_name=model_name,
        model_version=version,
        model_type=model_type,
        artifact_path=artifact_path,
        feature_schema_path=feature_schema_path,
        training_start="",
        training_end="",
        validation_start="",
        validation_end="",
        walk_forward_backtest_id=walk_forward_backtest_id,
        accuracy=float(metrics.get("accuracy", 0.0)),
        log_loss=float(metrics.get("log_loss", 999.0)),
        brier_score=float(metrics.get("brier_score", 999.0)),
        calibration_error=float(metrics.get("calibration_error", 999.0)),
        draw_quality=float(metrics.get("draw_quality", 0.0)),
        data_coverage=float(metrics.get("data_coverage", 0.0)),
        status="challenger",
    )
    register_model(db_path, record)
    champion = get_champion(db_path)
    if champion is None:
        promote_to_champion(db_path, version)
        return {"model_version": version, "promoted": True, "reason": "no_existing_champion"}

    decision = evaluate_promotion(registry_metrics(champion), metrics)
    if decision.accepted:
        promote_to_champion(db_path, version)
    return {
        "model_version": version,
        "promoted": decision.accepted,
        "reasons": decision.reasons,
        "checked_split": decision.checked_split,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run conservative retrain and promotion orchestration")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    result = run_retrain_pipeline(get_database_path(config))
    print(result)


if __name__ == "__main__":
    main()

