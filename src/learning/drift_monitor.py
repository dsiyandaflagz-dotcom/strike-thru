from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def get_reports_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("reports_dir", "reports"))


def _split_periods(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if df.empty:
        return df.copy(), df.copy()
    ordered = df.copy()
    ordered["date"] = pd.to_datetime(ordered["date"], errors="coerce")
    ordered = ordered.sort_values(["date", "match_id"]).reset_index(drop=True)
    midpoint = max(1, len(ordered) // 2)
    return ordered.iloc[:midpoint].copy(), ordered.iloc[midpoint:].copy()


def _mean_delta(first: pd.Series, second: pd.Series) -> dict[str, float | int | None]:
    first = pd.to_numeric(first, errors="coerce").dropna()
    second = pd.to_numeric(second, errors="coerce").dropna()
    return {
        "first_period_rows": int(len(first)),
        "second_period_rows": int(len(second)),
        "first_period_mean": float(first.mean()) if len(first) else None,
        "second_period_mean": float(second.mean()) if len(second) else None,
        "delta": float(second.mean() - first.mean()) if len(first) and len(second) else None,
    }


def _actual_label(home_score: int, away_score: int) -> int:
    if home_score > away_score:
        return 2
    if home_score < away_score:
        return 0
    return 1


def generate_drift_report(db_path: str | Path, reports_dir: str | Path = "reports") -> dict[str, Any]:
    create_schema(db_path)
    matches = safe_read_table(db_path, "matches")
    features = safe_read_table(db_path, "feature_rows")
    predictions = safe_read_table(db_path, "walk_forward_predictions")
    manager_features = safe_read_table(db_path, "manager_change_features")

    report: dict[str, Any] = {
        "report_type": "drift_report",
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "warnings": [],
        "model_registry_feed": {
            "metrics_available": True,
            "recommended_fields": ["data_coverage", "calibration_error"],
        },
        "evo_dev_feedback": {
            "enabled": False,
            "note": "Drift signals can guide future system-improvement candidates; no mutation is performed here.",
        },
    }
    if len(matches) < 4:
        report["warnings"].append("small_sample_drift_estimates_are_diagnostic_only")

    first_matches, second_matches = _split_periods(matches)
    if matches.empty:
        report["warnings"].append("matches_missing")
    else:
        report["goals_drift"] = _mean_delta(
            first_matches["home_score"].astype(float) + first_matches["away_score"].astype(float),
            second_matches["home_score"].astype(float) + second_matches["away_score"].astype(float),
        )
        report["draw_rate_drift"] = _mean_delta(
            (first_matches["home_score"] == first_matches["away_score"]).astype(float),
            (second_matches["home_score"] == second_matches["away_score"]).astype(float),
        )
        report["home_advantage_drift"] = _mean_delta(
            (first_matches["home_score"] > first_matches["away_score"]).astype(float),
            (second_matches["home_score"] > second_matches["away_score"]).astype(float),
        )

    if features.empty:
        report["warnings"].append("feature_rows_missing")
        report["feature_drift"] = {}
        report["missing_data_drift"] = {}
    else:
        first_features, second_features = _split_periods(features)
        feature_columns = [
            column
            for column in [
                "elo_difference",
                "home_last_5_points_per_game",
                "away_last_5_points_per_game",
                "data_coverage_score",
            ]
            if column in features.columns
        ]
        report["feature_drift"] = {
            column: _mean_delta(first_features[column], second_features[column])
            for column in feature_columns
        }
        missing_series = pd.to_numeric(features.get("missing_advanced_data_warning", pd.Series(dtype=float)), errors="coerce").fillna(0.0)
        report["missing_data_drift"] = _mean_delta(missing_series.iloc[:len(first_features)], missing_series.iloc[len(first_features):])

    if predictions.empty:
        report["warnings"].append("walk_forward_predictions_missing")
        report["confidence_drift"] = {}
        report["calibration_drift"] = {}
    else:
        pred = predictions.copy()
        pred["date"] = pd.to_datetime(pred.get("predicted_at", pred.get("created_at")), errors="coerce")
        pred["confidence"] = pred[["home_win_prob", "draw_prob", "away_win_prob"]].astype(float).max(axis=1)
        first_pred, second_pred = _split_periods(pred)
        report["confidence_drift"] = _mean_delta(first_pred["confidence"], second_pred["confidence"])
        if not matches.empty:
            labels = matches[["match_id", "home_score", "away_score"]].copy()
            labels["result_label"] = [
                _actual_label(int(home), int(away))
                for home, away in zip(labels["home_score"], labels["away_score"])
            ]
            pred = pred.merge(labels[["match_id", "result_label"]], on="match_id", how="left")
            probs = pred[["away_win_prob", "draw_prob", "home_win_prob"]].astype(float).to_numpy()
            probs = np.clip(probs, 1e-9, 1.0)
            probs = probs / probs.sum(axis=1, keepdims=True)
            pred["correct"] = probs.argmax(axis=1) == pred["result_label"].astype(int)
            pred["calibration_gap"] = pred["confidence"] - pred["correct"].astype(float)
            first_cal, second_cal = _split_periods(pred)
            report["calibration_drift"] = _mean_delta(first_cal["calibration_gap"], second_cal["calibration_gap"])

    if manager_features.empty:
        report["manager_change_effect_drift"] = {"warning": "manager_change_features_missing"}
    else:
        first_manager, second_manager = _split_periods(manager_features)
        signal = "manager_bounce_signal" if "manager_bounce_signal" in manager_features.columns else "feature_value"
        report["manager_change_effect_drift"] = _mean_delta(first_manager[signal], second_manager[signal])

    reports_path = Path(reports_dir)
    reports_path.mkdir(parents=True, exist_ok=True)
    (reports_path / "drift_report.json").write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    (reports_path / "drift_report.md").write_text(_markdown_drift_report(report), encoding="utf-8")
    _write_drift_metrics(db_path, report, reports_path / "drift_report.json")
    return report


def _write_drift_metrics(db_path: str | Path, report: dict[str, Any], report_path: Path) -> None:
    rows = []
    created_at = pd.Timestamp.utcnow().isoformat()
    for key, value in report.items():
        if not isinstance(value, dict) or "delta" not in value or value["delta"] is None:
            continue
        rows.append((pd.Timestamp.utcnow().date().isoformat(), key, float(value["delta"]), str(report_path), created_at))
    for key, group in report.get("feature_drift", {}).items():
        if isinstance(group, dict) and group.get("delta") is not None:
            rows.append((pd.Timestamp.utcnow().date().isoformat(), f"feature_drift:{key}", float(group["delta"]), str(report_path), created_at))
    if not rows:
        return
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO drift_reports (report_date, metric_name, metric_value, report_path, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def _markdown_drift_report(report: dict[str, Any]) -> str:
    lines = [
        "# Drift Report",
        "",
        "## Warnings",
    ]
    warnings = report.get("warnings") or ["none"]
    lines.extend(f"- {warning}" for warning in warnings)
    lines.extend(["", "## Drift Metrics", ""])
    for key in [
        "goals_drift",
        "draw_rate_drift",
        "home_advantage_drift",
        "confidence_drift",
        "calibration_drift",
        "missing_data_drift",
        "manager_change_effect_drift",
    ]:
        lines.append(f"### {key}")
        lines.append(json.dumps(report.get(key, {}), indent=2, sort_keys=True))
    lines.extend(["", "## Future Feeds", ""])
    lines.append(json.dumps({
        "model_registry_feed": report.get("model_registry_feed"),
        "evo_dev_feedback": report.get("evo_dev_feedback"),
    }, indent=2, sort_keys=True))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate model and data drift report")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    args = parser.parse_args()
    config = load_config(args.config)
    report = generate_drift_report(get_database_path(config), get_reports_dir(config))
    print(f"Generated drift report with {len(report.get('warnings', []))} warnings.")


if __name__ == "__main__":
    main()

