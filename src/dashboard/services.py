from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.dashboard.assets import get_competition_logo, get_country_flag, get_team_crest, visual_asset_status
from src.database.db import safe_read_table
from src.database.schema import create_schema
from src.models.predict_match import predict_match


TABLE_NAMES = [
    "teams",
    "matches",
    "current_team_elo",
    "current_ratings",
    "rolling_form_features",
    "feature_rows",
    "walk_forward_predictions",
    "walk_forward_error_history",
    "manager_change_features",
    "model_evaluations",
    "model_registry",
    "source_registry",
    "source_coverage_matrix",
    "feature_provenance",
    "feature_availability_by_match",
    "feature_availability_by_team_season",
    "normalized_events",
    "event_lineups",
    "event_substitutions",
    "live_momentum_snapshots",
    "tracked_competitions",
    "tracked_fixtures",
    "match_tracking_state",
    "live_match_snapshots",
    "live_prediction_updates",
    "source_fetch_schedule",
    "top5_tracking_runs",
    "raw_source_files",
    "source_ingestion_runs",
]


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def read_dashboard_tables(db_path: str | Path) -> dict[str, pd.DataFrame]:
    create_schema(db_path)
    return {name: safe_read_table(db_path, name) for name in TABLE_NAMES}


def get_branding_config(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "app_name": "Strike-Thru",
        "tagline": "The scores you need",
        "logo_dark_path": "assets/branding/strike-thru_logo_dark.png",
        "logo_light_path": "assets/branding/strike-thru_logo_light.png",
        "icon_path": "assets/branding/strike-thru_icon.png",
        "mark_path": "assets/branding/strike-thru_mark.png",
        "wordmark_path": "assets/branding/strike-thru_wordmark.png",
        "monochrome_path": "assets/branding/strike-thru_logo_monochrome.png",
        "favicon_path": "assets/branding/favicon.png",
        "show_branding_logo": True,
        **(config.get("branding", {}) or {}),
    }


def get_active_competitions(as_of_date: Any, filters: dict[str, Any] | None, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    del as_of_date, filters
    matches = tables.get("matches", pd.DataFrame())
    if matches.empty:
        return pd.DataFrame(columns=["competition", "country", "matches", "coverage_status"])
    grouped = matches.groupby(["competition", "country"], dropna=False).size().reset_index(name="matches")
    grouped["coverage_status"] = "partial"
    return grouped.sort_values(["competition", "country"]).reset_index(drop=True)


def get_fixtures(as_of_date: Any, competition_id: Any = None, status: str | None = None, tables: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    del competition_id
    tables = tables or {}
    matches = tables.get("matches", pd.DataFrame())
    if matches.empty:
        return pd.DataFrame(columns=["match_id", "date", "competition", "home_team", "away_team", "status", "coverage_status"])
    fixtures = matches.copy()
    fixtures["date"] = pd.to_datetime(fixtures["date"], errors="coerce")
    target = pd.to_datetime(as_of_date, errors="coerce")
    if not pd.isna(target):
        fixtures = fixtures[fixtures["date"].dt.date == target.date()]
    fixtures["status"] = "finished"
    if status and status != "all":
        fixtures = fixtures[fixtures["status"] == status]
    fixtures["coverage_status"] = "partial"
    return fixtures.sort_values(["date", "competition", "home_team"]).reset_index(drop=True)


def get_live_now(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    snapshots = tables.get("live_match_snapshots", pd.DataFrame())
    if snapshots.empty:
        return pd.DataFrame(columns=["match_id", "status", "minute", "confidence_label", "warning"])
    rows = snapshots.copy()
    rows["warning"] = rows.get("is_stale", 0).map(lambda value: "stale live feed" if int(value or 0) else "")
    return rows.sort_values("fetched_at").tail(20).reset_index(drop=True)


def get_top5_fixtures(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    fixtures = tables.get("tracked_fixtures", pd.DataFrame())
    if fixtures.empty:
        return pd.DataFrame(columns=["competition_key", "match_date", "status", "data_coverage_status", "prediction_readiness_status"])
    return fixtures.sort_values(["match_date", "competition_key"]).tail(20).reset_index(drop=True)


def get_tracking_health_summary(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    fixtures = tables.get("tracked_fixtures", pd.DataFrame())
    live = tables.get("live_match_snapshots", pd.DataFrame())
    schedule = tables.get("source_fetch_schedule", pd.DataFrame())
    source_runs = tables.get("source_ingestion_runs", pd.DataFrame())
    stale = int(live.get("is_stale", pd.Series(dtype=int)).fillna(0).astype(int).sum()) if not live.empty and "is_stale" in live else 0
    warnings = 0
    if not source_runs.empty and "warnings" in source_runs:
        warnings += int(source_runs["warnings"].fillna("").astype(str).ne("").sum())
    return {
        "fixtures_synced": int(len(fixtures)),
        "live_matches_detected": int(len(live)),
        "stale_live_feeds": stale,
        "source_warnings": warnings,
        "top5_coverage_score": _coverage_score(fixtures),
        "scheduler_rows": int(len(schedule)),
        "last_successful_fetch": _latest(source_runs, "finished_at"),
    }


def get_match_context(match_id: Any, as_of_date: Any, tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    del as_of_date
    matches = tables.get("matches", pd.DataFrame())
    if matches.empty or match_id is None:
        return {"available": False, "warnings": ["No verified fixture selected."]}
    rows = matches[matches["match_id"].astype(str) == str(match_id)]
    if rows.empty:
        return {"available": False, "warnings": ["Selected fixture not found."]}
    row = rows.iloc[0].to_dict()
    return {
        "available": True,
        "match_id": row.get("match_id"),
        "home_team": row.get("home_team"),
        "away_team": row.get("away_team"),
        "competition": row.get("competition"),
        "country": row.get("country"),
        "date": row.get("date"),
        "venue": row.get("stadium") or row.get("city") or "Unknown",
        "neutral": bool(row.get("neutral", 0)),
        "status": "finished",
        "score": f"{row.get('home_score', '')}-{row.get('away_score', '')}",
        "warnings": [],
    }


def get_prediction_readiness(match_id: Any, tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    coverage = get_match_data_coverage(match_id, tables)
    available = int((coverage["status"].isin(["available", "partial"])).sum()) if not coverage.empty else 0
    label = "Ready" if available >= 3 else "Low context"
    return {"label": label, "available_layers": available, "warnings": [] if available >= 3 else ["Low data coverage for this match."]}


def predict_selected_match(match_id: Any, as_of_date: Any, config: dict[str, Any], tables: dict[str, pd.DataFrame], visual_assets: dict[str, Any] | None = None) -> dict[str, Any]:
    del as_of_date, visual_assets
    context = get_match_context(match_id, None, tables)
    if not context.get("available"):
        return _empty_prediction(context.get("warnings", ["Prediction unavailable."]))
    try:
        return predict_match(
            str(context["home_team"]),
            str(context["away_team"]),
            1 if context.get("neutral") else 0,
            config_path=config.get("_config_path", "configs/default.yaml"),
            simulate=False,
        )
    except Exception as exc:
        return _empty_prediction([f"Prediction unavailable: {exc}"], context)


def get_match_data_coverage(match_id: Any, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    del match_id
    coverage = tables.get("source_coverage_matrix", pd.DataFrame())
    if coverage.empty:
        return pd.DataFrame([
            {"layer": layer, "status": "missing", "source": "", "confidence": "none", "used_in_prediction": False}
            for layer in ["result history", "team identity", "competition context", "lineup data", "substitution data", "event data", "passing data", "shot/xG data", "positional/tracking/360 data", "manager context", "transfer context", "news context", "financial proxy context"]
        ])
    rows = []
    for _, row in coverage.head(80).iterrows():
        rows.append({
            "layer": row.get("data_type", "unknown"),
            "status": row.get("coverage_status", "missing"),
            "source": row.get("source_id", ""),
            "confidence": row.get("confidence_label", "none"),
            "used_in_prediction": row.get("data_type") in {"match_results", "events", "passes", "shots"},
        })
    return pd.DataFrame(rows)


def get_match_key_reasons(match_id: Any, prediction_id: Any, tables: dict[str, pd.DataFrame]) -> list[str]:
    del match_id, prediction_id, tables
    return ["Reasons appear only when source-backed features are available."]


def get_live_match_state(match_id: Any, tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    live_snapshots = tables.get("live_match_snapshots", pd.DataFrame())
    if not live_snapshots.empty and "match_id" in live_snapshots:
        rows = live_snapshots[live_snapshots["match_id"].astype(str) == str(match_id)]
        if not rows.empty:
            latest = rows.sort_values("fetched_at").iloc[-1]
            return {
                "available": True,
                "minute": latest.get("minute"),
                "status": latest.get("status"),
                "confidence_label": latest.get("confidence_label", "low"),
                "warnings": ["Live feed stale."] if int(latest.get("is_stale", 0) or 0) else [],
            }
    snapshots = tables.get("live_momentum_snapshots", pd.DataFrame())
    if snapshots.empty:
        return {"available": False, "warnings": ["Live data unavailable for the selected match."]}
    rows = snapshots[snapshots["match_id"].astype(str) == str(match_id)]
    if rows.empty:
        return {"available": False, "warnings": ["Live data unavailable for the selected match."]}
    latest = rows.sort_values("minute").iloc[-1]
    return {"available": True, "minute": latest.get("minute"), "momentum_value": latest.get("momentum_value"), "warnings": []}


def get_model_health_summary(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    registry = tables.get("model_registry", pd.DataFrame())
    feature_rows = tables.get("feature_rows", pd.DataFrame())
    return {
        "champion_model": "Unavailable" if registry.empty else str(registry.tail(1).iloc[0].get("model_version", "Champion")),
        "feature_rows": int(len(feature_rows)),
        "health": "Needs data" if feature_rows.empty else "Operational",
    }


def get_evaluation_summary(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    evaluations = tables.get("model_evaluations", pd.DataFrame())
    errors = tables.get("walk_forward_error_history", pd.DataFrame())
    return {
        "rows": int(len(evaluations) + len(errors)),
        "brier_score": _metric(errors, "brier_score"),
        "log_loss": _metric(errors, "log_loss"),
        "calibration": _metric(errors, "calibration_error"),
    }


def get_source_coverage_summary(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    coverage = tables.get("source_coverage_matrix", pd.DataFrame())
    if coverage.empty:
        return {"available": 0, "partial": 0, "missing": 0, "total": 0}
    counts = coverage["coverage_status"].value_counts().to_dict()
    return {status: int(counts.get(status, 0)) for status in ["available", "partial", "missing", "blocked"]} | {"total": int(len(coverage))}


def get_visual_asset_coverage(config: dict[str, Any]) -> pd.DataFrame:
    return pd.DataFrame(visual_asset_status(config))


def _metric(frame: pd.DataFrame, metric_name: str) -> str:
    if frame.empty or "metric_name" not in frame.columns:
        return "Missing"
    rows = frame[frame["metric_name"] == metric_name]
    if rows.empty:
        return "Missing"
    return f"{float(rows.tail(1).iloc[0].get('metric_value', 0.0)):.3f}"


def _coverage_score(fixtures: pd.DataFrame) -> str:
    if fixtures.empty or "data_coverage_status" not in fixtures:
        return "0%"
    usable = fixtures["data_coverage_status"].isin(["available", "partial"]).mean()
    return f"{float(usable):.0%}"


def _latest(frame: pd.DataFrame, column: str) -> str:
    if frame.empty or column not in frame:
        return "Missing"
    values = frame[column].dropna().astype(str)
    values = values[values != ""]
    return "Missing" if values.empty else str(values.max())


def _empty_prediction(warnings: list[str], context: dict[str, Any] | None = None) -> dict[str, Any]:
    context = context or {}
    return {
        "home_team": context.get("home_team", "Home"),
        "away_team": context.get("away_team", "Away"),
        "home_win_probability": 0.0,
        "draw_probability": 0.0,
        "away_win_probability": 0.0,
        "expected_goals_home": 0.0,
        "expected_goals_away": 0.0,
        "most_likely_score": "Unavailable",
        "confidence_label": "none",
        "reliability_label": "unavailable",
        "model_version": "unavailable",
        "feature_schema_version": "unavailable",
        "key_reasons": [],
        "risk_factors": [],
        "missing_data_warnings": warnings,
        "data_coverage_score": 0.0,
    }
