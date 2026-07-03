from __future__ import annotations


def news_context_ablation_summary(with_news_metric: float, without_news_metric: float) -> dict[str, float | str]:
    delta = float(with_news_metric) - float(without_news_metric)
    return {
        "metric_delta": delta,
        "recommendation": "keep_disabled_until_more_evidence" if delta > 0 else "candidate_for_validation",
    }

