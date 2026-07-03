from __future__ import annotations

from pathlib import Path
from typing import Any


REPORT_PATH = Path("reports/player_feature_ablation.md")


def player_feature_ablation_summary(
    baseline_metric: float,
    with_player_features_metric: float,
    *,
    metric_name: str = "log_loss",
    report_path: str | Path = REPORT_PATH,
) -> dict[str, Any]:
    """Report whether player features help on validation metrics without hiding trade-offs."""
    baseline = float(baseline_metric)
    player = float(with_player_features_metric)
    delta = player - baseline
    helps = delta < 0.0 if metric_name in {"log_loss", "brier_score", "error"} else delta > 0.0
    recommendation = "candidate_for_validation" if helps else "keep_disabled_until_more_evidence"
    result = {
        "metric_name": metric_name,
        "baseline_metric": baseline,
        "with_player_features_metric": player,
        "metric_delta": delta,
        "player_features_help": helps,
        "recommendation": recommendation,
    }
    _write_report(result, report_path)
    return result


def _write_report(result: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Player Feature Ablation",
        "",
        f"Metric: {result['metric_name']}",
        f"Baseline: {result['baseline_metric']}",
        f"With player features: {result['with_player_features_metric']}",
        f"Delta: {result['metric_delta']}",
        f"Recommendation: {result['recommendation']}",
        "",
        "Player features should remain disabled unless they improve chronological validation without leakage.",
    ]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")

