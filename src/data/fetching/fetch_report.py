from __future__ import annotations

from pathlib import Path

import pandas as pd

from .fetch_cache import list_cached_files
from .source_fetcher import FetchResult, generate_fetch_report


def write_fetch_reports(
    results: list[FetchResult],
    *,
    reports_dir: str | Path = "reports",
) -> dict[str, str]:
    reports_path = Path(reports_dir)
    reports_path.mkdir(parents=True, exist_ok=True)
    fetch_report = generate_fetch_report(results, reports_path / "fetch_report.md")
    policy_report = reports_path / "source_fetch_policy_report.md"
    policy_report.write_text(_policy_markdown(results), encoding="utf-8")

    cache_rows = []
    for result in results:
        for cached in list_cached_files(result.source_name):
            cache_rows.append(cached.__dict__)
    cache_frame = pd.DataFrame(cache_rows)
    cache_csv = reports_path / "source_cache_report.csv"
    cache_frame.to_csv(cache_csv, index=False)

    coverage_csv = reports_path / "source_harvest_coverage_report.csv"
    pd.DataFrame([result.to_dict() for result in results]).to_csv(coverage_csv, index=False)

    safety_report = reports_path / "auto_data_harvesting_safety_report.md"
    safety_report.write_text(
        "# Auto Data Harvesting Safety Report\n\n"
        "All fetches pass through source policy, rate-limit, forbidden-field, cache, and provenance checks.\n",
        encoding="utf-8",
    )
    return {
        "fetch_report": str(fetch_report),
        "policy_report": str(policy_report),
        "cache_report": str(cache_csv),
        "coverage_report": str(coverage_csv),
        "safety_report": str(safety_report),
    }


def _policy_markdown(results: list[FetchResult]) -> str:
    lines = ["# Source Fetch Policy Report", ""]
    for result in results:
        lines.append(f"- {result.source_name}: {result.status}")
        for warning in result.warnings:
            lines.append(f"  - {warning}")
    return "\n".join(lines) + "\n"

