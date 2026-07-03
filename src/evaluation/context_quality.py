from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def reliability_label(match_count: int) -> str:
    if match_count < 30:
        return "insufficient_sample"
    if match_count < 100:
        return "low_confidence"
    if match_count < 300:
        return "moderate_confidence"
    return "high_confidence"


def context_quality_report(predictions: pd.DataFrame, group_by: str | list[str]) -> pd.DataFrame:
    if predictions.empty:
        return pd.DataFrame(columns=["context", "match_count", "log_loss", "brier_score", "accuracy", "reliability_label"])
    groups = [group_by] if isinstance(group_by, str) else list(group_by)
    rows: list[dict[str, Any]] = []
    for keys, frame in predictions.groupby(groups, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        match_count = len(frame)
        accuracy = float((frame.get("predicted_label", frame.get("result_label")) == frame.get("result_label")).mean()) if "result_label" in frame else 0.0
        missing_rate = float(frame.get("missing_data_rate", pd.Series([0] * match_count)).mean())
        mean_coverage = float(frame.get("data_coverage_score", pd.Series([0] * match_count)).mean())
        rows.append({
            **{group: key for group, key in zip(groups, keys)},
            "context": "|".join(str(key) for key in keys),
            "match_count": int(match_count),
            "log_loss": float(frame.get("log_loss", pd.Series([0.0] * match_count)).mean()),
            "brier_score": float(frame.get("brier_score", pd.Series([0.0] * match_count)).mean()),
            "calibration_error": float(frame.get("calibration_error", pd.Series([0.0] * match_count)).mean()),
            "expected_calibration_error": float(frame.get("expected_calibration_error", pd.Series([0.0] * match_count)).mean()),
            "accuracy": accuracy,
            "draw_quality": float(frame.get("draw_quality", pd.Series([0.0] * match_count)).mean()),
            "upset_quality": float(frame.get("upset_quality", pd.Series([0.0] * match_count)).mean()),
            "favourite_failure_rate": float(frame.get("favourite_failure", pd.Series([0.0] * match_count)).mean()),
            "overconfidence_rate": float(frame.get("overconfident", pd.Series([0.0] * match_count)).mean()),
            "underconfidence_rate": float(frame.get("underconfident", pd.Series([0.0] * match_count)).mean()),
            "mean_data_coverage_score": mean_coverage,
            "missing_data_rate": missing_rate,
            "confidence_interval_lower": 0.0,
            "confidence_interval_upper": 1.0,
            "reliability_label": reliability_label(match_count),
        })
    return pd.DataFrame(rows)


def write_context_quality_reports(predictions: pd.DataFrame, report_dir: str | Path = "reports") -> None:
    target = Path(report_dir)
    target.mkdir(parents=True, exist_ok=True)
    report = context_quality_report(predictions, ["continent", "competition"])
    report.to_json(target / "context_quality_report.json", orient="records", indent=2)
    (target / "context_quality_report.md").write_text("# Context Quality Report\n\nGenerated context quality summary.\n", encoding="utf-8")
    context_quality_report(predictions, "league").to_csv(target / "league_quality_report.csv", index=False)
    context_quality_report(predictions, "continent").to_csv(target / "continent_quality_report.csv", index=False)

