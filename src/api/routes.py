from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter

from src.cli.common import load_config
from src.dashboard.services import read_dashboard_tables, get_live_now, get_top5_fixtures, get_tracking_health_summary


router = APIRouter()


def _tables() -> tuple[dict[str, Any], dict[str, Any]]:
    config = load_config()
    db_path = Path(config.get("database_path", "data/processed/football_intelligence.sqlite3"))
    return config, read_dashboard_tables(db_path)


@router.get("/tracking/top5")
def get_tracking_top5() -> dict[str, Any]:
    _, tables = _tables()
    return {"fixtures": get_top5_fixtures(tables).to_dict(orient="records"), "health": get_tracking_health_summary(tables)}


@router.get("/tracking/fixtures")
def get_tracking_fixtures() -> dict[str, Any]:
    _, tables = _tables()
    return {"fixtures": get_top5_fixtures(tables).to_dict(orient="records")}


@router.get("/tracking/live")
def get_tracking_live() -> dict[str, Any]:
    _, tables = _tables()
    return {"live": get_live_now(tables).to_dict(orient="records"), "warnings": ["No live values are invented when sources are unavailable."]}


@router.get("/tracking/match/{match_id}")
def get_tracking_match(match_id: int) -> dict[str, Any]:
    _, tables = _tables()
    state = tables.get("match_tracking_state")
    if state is None or state.empty:
        return {"match_id": match_id, "warnings": ["No tracking state available."]}
    rows = state[state["match_id"].astype(str) == str(match_id)]
    return {"match_id": match_id, "state": rows.to_dict(orient="records")}


@router.get("/tracking/source-health")
def get_tracking_source_health() -> dict[str, Any]:
    _, tables = _tables()
    return get_tracking_health_summary(tables)


@router.get("/prediction/live/{match_id}")
def get_live_prediction(match_id: int) -> dict[str, Any]:
    _, tables = _tables()
    live_updates = tables.get("live_prediction_updates")
    if live_updates is None or live_updates.empty:
        return {"match_id": match_id, "available": False, "warnings": ["Live prediction unavailable; no current-minute snapshot exists."]}
    rows = live_updates[live_updates["match_id"].astype(str) == str(match_id)]
    return {"match_id": match_id, "updates": rows.to_dict(orient="records")}


@router.post("/tracking/run-once")
def post_tracking_run_once() -> dict[str, Any]:
    return {"started": False, "warnings": ["Use CLI scheduler for controlled runs; API endpoint does not trigger expensive work."]}

