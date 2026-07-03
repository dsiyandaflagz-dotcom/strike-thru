from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection, safe_read_table


REPORT_PATH = Path("reports/line_breaking_pass_report.csv")


def positional_context_available(db_path: str | Path) -> bool:
    coverage = safe_read_table(db_path, "source_coverage_matrix")
    if coverage.empty:
        return False
    rows = coverage[
        coverage["data_type"].isin(["tracking", "positional_freeze_frame"])
        & coverage["coverage_status"].isin(["available", "partial"])
    ]
    snapshots = safe_read_table(db_path, "positional_snapshots")
    return not rows.empty and not snapshots.empty


def build_line_breaking_pass_features(
    db_path: str | Path,
    *,
    allow_proxy: bool = True,
    report_path: str | Path = REPORT_PATH,
) -> pd.DataFrame:
    """Build line-breaking pass features with confidence tied to positional evidence."""
    events = safe_read_table(db_path, "normalized_events")
    if events.empty or "event_type" not in events.columns:
        frame = _disabled("pass data missing; line-breaking disabled")
        _write(frame, report_path)
        return frame
    passes = events[events["event_type"] == "pass"].copy()
    if passes.empty:
        frame = _disabled("pass data missing; line-breaking disabled")
        _write(frame, report_path)
        return frame

    has_positioning = positional_context_available(db_path)
    if not has_positioning and not allow_proxy:
        frame = _disabled("positional/360/tracking context missing; high-confidence line-breaking disabled")
        _write(frame, report_path)
        return frame

    rows: list[dict[str, Any]] = []
    storage_rows: list[tuple[Any, ...]] = []
    for (match_id, player_id), group in passes.groupby(["match_id", "player_id"], dropna=False):
        if pd.isna(player_id):
            continue
        total = len(group)
        line_breaking = group.apply(_geometry_proxy_line_break, axis=1).sum()
        confidence = "high" if has_positioning else "low_proxy"
        warning = "" if has_positioning else "proxy line-breaking from pass geometry only; lower confidence"
        rate = float(line_breaking / total) if total else 0.0
        rows.append({
            "match_id": match_id,
            "player_id": player_id,
            "pass_count": int(total),
            "line_breaking_passes": int(line_breaking),
            "player_line_breaking_pass_rate": rate,
            "confidence_label": confidence,
            "missing_data_warning": warning,
            "feature_disabled": False,
        })
        storage_rows.append((match_id, player_id, None, rate, warning, pd.Timestamp.utcnow().isoformat()))
    _store_line_breaking_rows(db_path, storage_rows)
    frame = pd.DataFrame(rows)
    _write(frame, report_path)
    return frame


def _geometry_proxy_line_break(row: pd.Series) -> bool:
    if pd.isna(row.get("x")) or pd.isna(row.get("end_x")) or pd.isna(row.get("y")) or pd.isna(row.get("end_y")):
        return False
    forward_gain = float(row["end_x"]) - float(row["x"])
    centrality = 18.0 <= float(row["end_y"]) <= 62.0
    zone_jump = float(row["x"]) < 80.0 <= float(row["end_x"])
    return forward_gain >= 25.0 and centrality and zone_jump


def _store_line_breaking_rows(db_path: str | Path, rows: list[tuple[Any, ...]]) -> None:
    if not rows:
        return
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO line_breaking_passes
                (match_id, player_id, event_id, value, missing_data_warning, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def _disabled(warning: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "feature_group": "line_breaking_passes",
        "feature_disabled": True,
        "coverage_status": "missing",
        "confidence_label": "none",
        "missing_data_warning": warning,
    }])


def _write(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)

