from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from ..database.db import safe_read_table
from ..database.schema import create_schema
from ..evaluation.metrics import brier_score, log_loss


CLASS_LABELS = [0, 1, 2]


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def get_reports_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("reports_dir", "reports"))


def _actual_label(home_score: int, away_score: int) -> int:
    if home_score > away_score:
        return 2
    if home_score < away_score:
        return 0
    return 1


def _safe_probs(df: pd.DataFrame) -> np.ndarray:
    probs = df[["away_win_prob", "draw_prob", "home_win_prob"]].astype(float).to_numpy()
    probs = np.clip(probs, 1e-9, 1.0)
    return probs / probs.sum(axis=1, keepdims=True)


def _metric_summary(df: pd.DataFrame) -> dict[str, float | int | str]:
    if df.empty:
        return {"rows": 0, "warning": "no_rows_available"}
    y = df["result_label"].astype(int).to_numpy()
    probs = _safe_probs(df)
    return {
        "rows": int(len(df)),
        "log_loss": float(log_loss(y, probs)),
        "brier_score": float(brier_score(y, probs)),
        "accuracy": float((probs.argmax(axis=1) == y).mean()),
    }


def _group_metrics(df: pd.DataFrame, group_column: str) -> dict[str, dict[str, float | int | str]]:
    if df.empty or group_column not in df.columns:
        return {}
    return {
        str(group): _metric_summary(group_df)
        for group, group_df in df.groupby(group_column, dropna=False)
    }


def build_prediction_analysis_frame(db_path: str | Path) -> pd.DataFrame:
    create_schema(db_path)
    predictions = safe_read_table(db_path, "walk_forward_predictions")
    matches = safe_read_table(db_path, "matches")
    features = safe_read_table(db_path, "feature_rows")
    if predictions.empty or matches.empty:
        return pd.DataFrame()

    frame = predictions.merge(
        matches[[
            "match_id",
            "date",
            "home_team",
            "away_team",
            "home_score",
            "away_score",
            "competition",
            "country",
            "neutral",
        ]],
        on="match_id",
        how="left",
    )
    if not features.empty:
        optional_columns = [
            column
            for column in [
                "match_id",
                "data_coverage_score",
                "home_manager_change_known",
                "away_manager_change_known",
                "missing_data_warnings",
            ]
            if column in features.columns
        ]
        frame = frame.merge(features[optional_columns], on="match_id", how="left")
    frame["result_label"] = [
        _actual_label(int(home), int(away))
        for home, away in zip(frame["home_score"], frame["away_score"])
    ]
    probs = _safe_probs(frame)
    frame["predicted_label"] = probs.argmax(axis=1)
    frame["max_probability"] = probs.max(axis=1)
    frame["predicted_draw_probability"] = frame["draw_prob"].astype(float)
    frame["prediction_correct"] = frame["predicted_label"] == frame["result_label"]
    frame["venue_type"] = np.where(frame["neutral"].astype(int) == 1, "neutral", "home_away")
    frame["data_coverage_bucket"] = pd.cut(
        pd.to_numeric(frame.get("data_coverage_score", 0.0), errors="coerce").fillna(0.0),
        bins=[-0.01, 0.5, 0.8, 1.0],
        labels=["low", "medium", "high"],
    ).astype(str)
    return frame


def generate_error_analysis(db_path: str | Path, reports_dir: str | Path = "reports") -> dict[str, Any]:
    frame = build_prediction_analysis_frame(db_path)
    report: dict[str, Any] = {
        "report_type": "error_analysis",
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "rows": int(len(frame)),
        "warnings": [],
        "model_registry_feed": {
            "metrics_available": False,
            "recommended_fields": ["log_loss", "brier_score", "calibration_error", "draw_quality", "data_coverage"],
        },
        "evo_dev_feedback": {
            "enabled": False,
            "note": "Report can feed future system-improvement candidates; it does not mutate protected hubs.",
        },
    }
    if frame.empty:
        report["warnings"].append("walk_forward_predictions_or_matches_missing")
    else:
        report["overall"] = _metric_summary(frame)
        report["model_registry_feed"]["metrics_available"] = True
        report["log_loss_by_competition"] = _group_metrics(frame, "competition")
        report["brier_score_by_competition"] = {
            key: {"rows": value["rows"], "brier_score": value.get("brier_score")}
            for key, value in report["log_loss_by_competition"].items()
        }
        report["performance_by_data_coverage"] = _group_metrics(frame, "data_coverage_bucket")
        report["failures_by_home_away_neutral"] = _group_metrics(frame[~frame["prediction_correct"]], "venue_type")

        frame["probability_bucket"] = pd.cut(
            frame["max_probability"],
            bins=[0.0, 0.4, 0.6, 0.8, 1.0],
            labels=["0.0-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"],
        ).astype(str)
        report["calibration_by_probability_bucket"] = {
            bucket: {
                "rows": int(len(bucket_df)),
                "mean_confidence": float(bucket_df["max_probability"].mean()),
                "accuracy": float(bucket_df["prediction_correct"].mean()),
            }
            for bucket, bucket_df in frame.groupby("probability_bucket")
        }
        draws = frame[frame["result_label"] == 1]
        report["draw_quality"] = {
            "draw_rows": int(len(draws)),
            "mean_draw_probability_on_actual_draws": float(draws["draw_prob"].mean()) if len(draws) else None,
            "underpredicted_draws": int(((draws["draw_prob"] < 0.25).sum())) if len(draws) else 0,
        }
        favourites_failed = frame[(frame["predicted_label"] != frame["result_label"]) & (frame["max_probability"] >= 0.5)]
        report["upset_quality"] = {
            "favourite_failure_count": int(len(favourites_failed)),
            "mean_probability_on_favourite_failures": float(favourites_failed["max_probability"].mean()) if len(favourites_failed) else None,
        }
        report["favourite_failure_cases"] = favourites_failed[[
            "match_id",
            "home_team",
            "away_team",
            "home_score",
            "away_score",
            "max_probability",
        ]].head(25).to_dict("records")
        report["underpredicted_draws"] = draws[draws["draw_prob"] < 0.25].head(25).to_dict("records")
        report["overconfident_favourites"] = frame[(~frame["prediction_correct"]) & (frame["max_probability"] >= 0.7)].head(25).to_dict("records")
        manager_cols = ["home_manager_change_known", "away_manager_change_known"]
        if all(column in frame.columns for column in manager_cols):
            manager_mask = frame[manager_cols].fillna(0).astype(float).sum(axis=1) > 0
            report["manager_change_failures"] = _metric_summary(frame[manager_mask & ~frame["prediction_correct"]])
        else:
            report["manager_change_failures"] = {"rows": 0, "warning": "manager_change_features_missing"}
        country_counts = frame["country"].value_counts(dropna=False)
        low_data_countries = set(country_counts[country_counts <= 2].index.astype(str))
        low_data_mask = frame["country"].astype(str).isin(low_data_countries)
        report["low_data_international_failures"] = _metric_summary(frame[low_data_mask & ~frame["prediction_correct"]])

    reports_path = Path(reports_dir)
    reports_path.mkdir(parents=True, exist_ok=True)
    json_path = reports_path / "error_analysis.json"
    md_path = reports_path / "error_analysis.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    md_path.write_text(_markdown_error_report(report), encoding="utf-8")
    return report


def _markdown_error_report(report: dict[str, Any]) -> str:
    lines = [
        "# Error Analysis",
        "",
        f"Rows analysed: {report.get('rows', 0)}",
        "",
        "## Warnings",
    ]
    warnings = report.get("warnings") or ["none"]
    lines.extend(f"- {warning}" for warning in warnings)
    lines.extend(["", "## Overall", ""])
    lines.append(json.dumps(report.get("overall", {}), indent=2, sort_keys=True))
    lines.extend(["", "## Model Registry and Evo-Dev Feed", ""])
    lines.append(json.dumps({
        "model_registry_feed": report.get("model_registry_feed"),
        "evo_dev_feedback": report.get("evo_dev_feedback"),
    }, indent=2, sort_keys=True))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate error analysis reports")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    report = generate_error_analysis(get_database_path(config), get_reports_dir(config))
    print(f"Generated error analysis for {report['rows']} rows.")


if __name__ == "__main__":
    main()

