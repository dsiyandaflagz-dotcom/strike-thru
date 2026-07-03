from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class DataCoverageFitness:
    source_coverage_score: float
    source_reliability_score: float
    provenance_completeness_score: float
    missing_data_robustness: float
    cache_reproducibility_score: float
    fetch_cost_score: float
    rate_limit_safety_score: float
    manual_only_warning_quality: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_data_coverage_fitness(metrics: Mapping[str, Any]) -> DataCoverageFitness:
    return DataCoverageFitness(
        source_coverage_score=_bounded(metrics.get("source_coverage_score", 0.0)),
        source_reliability_score=_bounded(metrics.get("source_reliability_score", 0.0)),
        provenance_completeness_score=_bounded(metrics.get("provenance_completeness_score", 0.0)),
        missing_data_robustness=_bounded(metrics.get("missing_data_robustness", 0.0)),
        cache_reproducibility_score=_bounded(metrics.get("cache_reproducibility_score", 0.0)),
        fetch_cost_score=_bounded(metrics.get("fetch_cost_score", 1.0)),
        rate_limit_safety_score=_bounded(metrics.get("rate_limit_safety_score", 0.0)),
        manual_only_warning_quality=_bounded(metrics.get("manual_only_warning_quality", 0.0)),
    )


def acquisition_descriptors(metrics: Mapping[str, Any]) -> dict[str, str]:
    return {
        "data_coverage_level": _level(metrics.get("source_coverage_score", 0.0)),
        "source_reliability_level": _level(metrics.get("source_reliability_score", 0.0)),
        "event_data_availability": str(metrics.get("event_data_availability", "missing")),
        "lineup_data_availability": str(metrics.get("lineup_data_availability", "missing")),
        "positional_tracking_availability": str(metrics.get("positional_tracking_availability", "missing")),
        "news_context_availability": str(metrics.get("news_context_availability", "missing")),
        "auto_fetch_success_level": _level(metrics.get("auto_fetch_success_score", 0.0)),
        "cache_freshness_level": _level(metrics.get("cache_freshness_score", 0.0)),
    }


def _bounded(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0.0
    return max(0.0, min(1.0, number))


def _level(value: Any) -> str:
    score = _bounded(value)
    if score >= 0.75:
        return "high"
    if score >= 0.40:
        return "medium"
    if score > 0:
        return "low"
    return "missing"

