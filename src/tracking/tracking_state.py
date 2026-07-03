from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import safe_read_table, upsert_dataframe
from src.database.schema import create_schema


LIFECYCLE_PHASES = [
    "discovered_fixture",
    "scheduled",
    "pre_match_context_refresh",
    "pre_match_prediction_ready",
    "lineup_window",
    "live_if_source_available",
    "halftime_if_available",
    "full_time_pending_confirmation",
    "final_confirmed",
    "post_match_update_complete",
    "archived",
]


def upsert_tracking_state(db_path: str | Path, match_id: int, lifecycle_phase: str, **fields: Any) -> dict[str, Any]:
    if lifecycle_phase not in LIFECYCLE_PHASES:
        raise ValueError(f"Unknown lifecycle phase: {lifecycle_phase}")
    create_schema(db_path)
    row = {
        "match_id": int(match_id),
        "tracking_status": fields.get("tracking_status", "active"),
        "lifecycle_phase": lifecycle_phase,
        "pre_match_prediction_id": fields.get("pre_match_prediction_id"),
        "latest_live_prediction_id": fields.get("latest_live_prediction_id"),
        "post_match_credit_report_id": fields.get("post_match_credit_report_id"),
        "last_successful_fetch_at": fields.get("last_successful_fetch_at"),
        "last_failed_fetch_at": fields.get("last_failed_fetch_at"),
        "failure_reason": fields.get("failure_reason"),
        "stale_data_warning": fields.get("stale_data_warning"),
        "missing_data_warnings_json": fields.get("missing_data_warnings_json", "[]"),
        "source_confidence_label": fields.get("source_confidence_label", "low"),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    upsert_dataframe(db_path, "match_tracking_state", pd.DataFrame([row]), ["match_id"])
    return row


def get_tracking_state(db_path: str | Path, match_id: int) -> dict[str, Any]:
    state = safe_read_table(db_path, "match_tracking_state")
    if state.empty:
        return {"match_id": match_id, "lifecycle_phase": "discovered_fixture", "warnings": ["No tracking state exists yet."]}
    rows = state[state["match_id"].astype(str) == str(match_id)]
    if rows.empty:
        return {"match_id": match_id, "lifecycle_phase": "discovered_fixture", "warnings": ["No tracking state exists for this match."]}
    return rows.tail(1).iloc[0].to_dict()

