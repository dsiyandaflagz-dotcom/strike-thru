from __future__ import annotations

from pathlib import Path
from typing import Any


REPORT_PATH = Path("reports/momentum_ablation.md")


def momentum_ablation_summary(
    baseline_metric: float,
    with_momentum_metric: float,
    *,
    metric_name: str = "log_loss",
    report_path: str | Path = REPORT_PATH,
) -> dict[str, Any]:
    baseline = float(baseline_metric)
    momentum = float(with_momentum_metric)
    delta = momentum - baseline
    helps = delta < 0.0 if metric_name in {"log_loss", "brier_score", "error"} else delta > 0.0
    recommendation = "candidate_for_validation" if helps else "keep_disabled_until_more_evidence"
    result = {
        "metric_name": metric_name,
        "baseline_metric": baseline,
        "with_momentum_metric": momentum,
        "metric_delta": delta,
        "momentum_features_help": helps,
        "recommendation": recommendation,
    }
    _write_report(result, report_path)
    return result


def _write_report(result: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Momentum Ablation",
        "",
        f"Metric: {result['metric_name']}",
        f"Baseline: {result['baseline_metric']}",
        f"With momentum: {result['with_momentum_metric']}",
        f"Delta: {result['metric_delta']}",
        f"Recommendation: {result['recommendation']}",
        "",
        "Momentum remains a derived feature and should stay disabled unless chronological validation improves safely.",
    ]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")

