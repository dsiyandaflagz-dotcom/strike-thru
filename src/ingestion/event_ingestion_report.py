from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import safe_read_table

from .event_data_ingestor import write_event_source_coverage
from .ingestion_common import source_coverage_rows
from .pass_event_ingestor import write_passing_data_coverage
from .player_mapper import write_player_mapping_report, write_unresolved_player_report
from .positional_snapshot_ingestor import write_positional_data_coverage


def generate_event_ingestion_report(db_path: str | Path, report_dir: str | Path = "reports") -> dict[str, Any]:
    """Write Prompt 20 ingestion coverage and mapping reports."""
    target = Path(report_dir)
    target.mkdir(parents=True, exist_ok=True)
    normalized = safe_read_table(db_path, "normalized_events")
    raw = safe_read_table(db_path, "raw_event_records")
    mappings = safe_read_table(db_path, "provider_player_ids")
    unresolved = safe_read_table(db_path, "unresolved_player_mappings")
    coverage_rows = source_coverage_rows(db_path)

    event_rows = _filter_coverage(coverage_rows, {"events", "passes", "shots", "lineups", "tracking", "positional_freeze_frame"})
    passing_rows = _filter_coverage(coverage_rows, {"passes", "aggregate_passing"})
    positional_rows = _filter_coverage(coverage_rows, {"tracking", "positional_freeze_frame"})
    write_event_source_coverage(event_rows, target / "event_source_coverage.csv")
    write_passing_data_coverage(passing_rows, target / "passing_data_coverage.csv")
    write_positional_data_coverage([
        {
            "source_id": row.get("source_id"),
            "data_type": row.get("data_type"),
            "coverage_status": row.get("coverage_status"),
            "confidence_label": row.get("confidence_label"),
            "is_tracking": row.get("data_type") == "tracking",
            "warning": row.get("limitations", ""),
        }
        for row in positional_rows
    ], target / "positional_data_coverage.csv")
    write_player_mapping_report(db_path, target / "player_mapping_report.csv")
    write_unresolved_player_report(db_path, target / "unresolved_player_mappings.csv")

    summary = {
        "raw_event_records": int(len(raw)),
        "normalized_events": int(len(normalized)),
        "provider_player_mappings": int(len(mappings)),
        "unresolved_player_mappings": int(len(unresolved)),
    }
    lines = [
        "# Event Ingestion Report",
        "",
        f"Raw event records preserved: {summary['raw_event_records']}",
        f"Normalized event rows: {summary['normalized_events']}",
        f"Provider player mappings: {summary['provider_player_mappings']}",
        f"Unresolved player mappings: {summary['unresolved_player_mappings']}",
        "",
        "Unsupported or missing feature groups stay disabled with warnings; advanced values are not invented.",
    ]
    (target / "event_ingestion_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def _filter_coverage(rows: list[dict[str, Any]], data_types: set[str]) -> list[dict[str, Any]]:
    if not rows:
        return []
    frame = pd.DataFrame(rows)
    if "data_type" not in frame.columns:
        return []
    return frame[frame["data_type"].isin(data_types)].to_dict(orient="records")

