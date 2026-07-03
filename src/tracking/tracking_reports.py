from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.database.db import safe_read_table


def generate_tracking_reports(db_path: str | Path, reports_dir: str | Path = "reports") -> dict[str, str]:
    reports = Path(reports_dir)
    reports.mkdir(parents=True, exist_ok=True)
    competitions = safe_read_table(db_path, "tracked_competitions")
    fixtures = safe_read_table(db_path, "tracked_fixtures")
    live = safe_read_table(db_path, "live_match_snapshots")
    updates = safe_read_table(db_path, "live_prediction_updates")
    state = safe_read_table(db_path, "match_tracking_state")

    paths = {
        "top5_fixture_coverage": reports / "top5_fixture_coverage.csv",
        "live_prediction_updates": reports / "live_prediction_updates.csv",
        "tracking_source_health": reports / "tracking_source_health.csv",
        "match_lifecycle": reports / "match_lifecycle_report.csv",
        "top5_evo_dev_tracking_mistakes": reports / "top5_evo_dev_tracking_mistakes.csv",
        "live_monitor_report": reports / "live_monitor_report.md",
        "top5_tracking_report": reports / "top5_tracking_report.md",
    }
    fixtures.to_csv(paths["top5_fixture_coverage"], index=False)
    updates.to_csv(paths["live_prediction_updates"], index=False)
    state.to_csv(paths["match_lifecycle"], index=False)
    pd.DataFrame([{"status": "ok" if not live.empty else "live_unavailable", "warnings": "No live feed configured." if live.empty else ""}]).to_csv(paths["tracking_source_health"], index=False)
    pd.DataFrame(columns=["match_id", "mistake_code"]).to_csv(paths["top5_evo_dev_tracking_mistakes"], index=False)
    paths["live_monitor_report"].write_text("# Live Monitor Report\n\nLive feed unavailable unless a safe source and key are configured.\n", encoding="utf-8")
    paths["top5_tracking_report"].write_text(f"# Top 5 Tracking Report\n\nCompetitions: {len(competitions)}\nFixtures: {len(fixtures)}\n", encoding="utf-8")
    return {name: str(path) for name, path in paths.items()}

