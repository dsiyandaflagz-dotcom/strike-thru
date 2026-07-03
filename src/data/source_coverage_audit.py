from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection
from src.database.schema import create_schema

from .source_registry import COVERAGE_STATUSES, list_sources, validate_source


@dataclass(frozen=True)
class CoverageRecord:
    source_id: str
    data_type: str
    coverage_status: str
    confidence_label: str
    usable_for_training: bool
    usable_for_prediction: bool
    limitations: str
    team_id: int | None = None
    competition_id: int | None = None
    season: str | None = None
    country: str | None = None
    continent: str | None = None
    confederation: str | None = None
    date_start: str | None = None
    date_end: str | None = None
    match_count_available: int = 0
    match_count_expected: int = 0
    player_count_available: int = 0
    event_count_available: int = 0
    checked_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def make_coverage_record(
    source_id: str,
    data_type: str,
    *,
    available: bool = False,
    partial: bool = False,
    blocked: bool = False,
    limitations: str = "",
    **kwargs: Any,
) -> CoverageRecord:
    if blocked:
        status = "blocked"
    elif available:
        status = "available"
    elif partial:
        status = "partial"
    else:
        status = "missing"
    if status not in COVERAGE_STATUSES:
        raise ValueError(f"Unsupported coverage status: {status}")
    confidence = "high" if status == "available" else "medium" if status == "partial" else "none"
    return CoverageRecord(
        source_id=source_id,
        data_type=data_type,
        coverage_status=status,
        confidence_label=confidence,
        usable_for_training=status in {"available", "partial"},
        usable_for_prediction=status in {"available", "partial"},
        limitations=limitations or _default_limitation(status),
        **kwargs,
    )


def audit_configured_sources() -> list[CoverageRecord]:
    records: list[CoverageRecord] = []
    for source in list_sources():
        if source.is_blocked:
            records.append(make_coverage_record(source.source_id, "blocked", blocked=True, limitations=source.blocked_reason))
            continue
        for layer in source.data_layers_supported or ["unknown"]:
            records.append(make_coverage_record(
                source.source_id,
                layer,
                partial=True,
                limitations=source.coverage_notes,
            ))
    return records


def feature_availability_for_match(match_id: int, feature_group: str, coverage_status: str) -> dict[str, Any]:
    warning = "" if coverage_status == "available" else f"{feature_group} data is {coverage_status}; feature group disabled or downgraded."
    return {
        "match_id": match_id,
        "feature_group": feature_group,
        "coverage_status": coverage_status,
        "confidence_label": "high" if coverage_status == "available" else "low",
        "warning": warning,
        "disabled": coverage_status in {"missing", "blocked", "unverified"},
    }


def write_coverage_outputs(records: list[CoverageRecord], report_dir: str | Path = "reports") -> None:
    target = Path(report_dir)
    target.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame([record.to_dict() for record in records])
    frame.to_csv(target / "source_coverage_matrix.csv", index=False)
    missing = frame[frame["coverage_status"].isin(["missing", "blocked", "unverified"])] if not frame.empty else frame
    lines = ["# Missing Data Report", "", f"Total coverage rows: {len(frame)}", f"Missing/blocked/unverified rows: {len(missing)}"]
    (target / "missing_data_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_coverage_records(db_path: str | Path, records: list[CoverageRecord]) -> int:
    create_schema(db_path)
    rows = [record.to_dict() for record in records]
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO source_coverage_matrix (
                source_id, data_type, team_id, competition_id, season, country, continent,
                confederation, date_start, date_end, coverage_status, match_count_available,
                match_count_expected, player_count_available, event_count_available,
                confidence_label, usable_for_training, usable_for_prediction, limitations, checked_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["source_id"], row["data_type"], row["team_id"], row["competition_id"], row["season"],
                    row["country"], row["continent"], row["confederation"], row["date_start"], row["date_end"],
                    row["coverage_status"], row["match_count_available"], row["match_count_expected"],
                    row["player_count_available"], row["event_count_available"], row["confidence_label"],
                    int(row["usable_for_training"]), int(row["usable_for_prediction"]), row["limitations"], row["checked_at"],
                )
                for row in rows
            ],
        )
        conn.commit()
    return len(rows)


def _default_limitation(status: str) -> str:
    if status == "missing":
        return "Missing data disables or downgrades dependent feature groups."
    if status == "blocked":
        return "Blocked by source policy."
    return "Coverage must be checked by competition, season, and as_of_date."
