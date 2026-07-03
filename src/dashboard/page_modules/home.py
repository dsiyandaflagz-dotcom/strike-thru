from __future__ import annotations

import pandas as pd

from src.dashboard.components import badge, card, metric_card, page_header, safe_columns, safe_dataframe, warning
from src.dashboard.services import (
    get_active_competitions,
    get_evaluation_summary,
    get_live_now,
    get_model_health_summary,
    get_source_coverage_summary,
    get_top5_fixtures,
    get_tracking_health_summary,
)


def render_home(st, config, db_path, tables) -> None:
    del db_path
    page_header(st, "Home", "Overview of today's football intelligence.")
    health = get_model_health_summary(tables)
    evaluation = get_evaluation_summary(tables)
    coverage = get_source_coverage_summary(tables)
    competitions = get_active_competitions(pd.Timestamp.today().date(), {}, tables)
    columns = safe_columns(st, 4)
    metric_card(columns[0], "Champion Model", health["champion_model"])
    metric_card(columns[1], "Prediction Quality", evaluation["log_loss"])
    metric_card(columns[2], "Active Competitions", len(competitions))
    metric_card(columns[3], "Data Coverage", f"{coverage.get('available', 0)} available")

    tracking = get_tracking_health_summary(tables)
    columns = safe_columns(st, 5)
    metric_card(columns[0], "Fixtures Synced", tracking["fixtures_synced"])
    metric_card(columns[1], "Live Matches", tracking["live_matches_detected"])
    metric_card(columns[2], "Stale Feeds", tracking["stale_live_feeds"])
    metric_card(columns[3], "Source Warnings", tracking["source_warnings"])
    metric_card(columns[4], "Top 5 Coverage", tracking["top5_coverage_score"])

    card(st, "Live Now", "Live feeds appear only when a safe configured source is available.")
    live_now = get_live_now(tables)
    if live_now.empty:
        warning(st, "No source-backed live matches are available.")
    else:
        safe_dataframe(st, live_now)

    card(st, "Today's Top 5 Fixtures", "Fixture rows come from tracked competitions or verified local data.")
    top5 = get_top5_fixtures(tables)
    if top5.empty:
        warning(st, "No top-five fixture tracking rows are loaded yet.")
    else:
        safe_dataframe(st, top5)

    matches = tables.get("matches", pd.DataFrame())
    if matches.empty:
        card(st, "No match data loaded yet.", "<p>Run the MVP pipeline to unlock fixtures, predictions, and model diagnostics.</p><code>python -m src.data_ingestion.load_matches_csv</code><br><code>python -m src.ratings.elo_engine</code><br><code>python -m src.features.build_feature_table</code><br><code>python -m src.models.train_result_model</code>")
    else:
        card(st, "Today in Football", f"{badge('Verified local fixtures', 'ok')} {badge('Coverage checked', 'warn')}")
        safe_dataframe(st, matches[["date", "competition", "home_team", "away_team", "neutral"]].tail(12))

    card(st, "Quick Insights", "Source-backed insights appear here after model evaluation and coverage reports are generated.")
    card(st, "Recent Evaluation Summary", f"Brier score: {evaluation['brier_score']}<br>Log loss: {evaluation['log_loss']}<br>Calibration: {evaluation['calibration']}")
    coverage_frame = pd.DataFrame([coverage])
    safe_dataframe(st, coverage_frame)
    card(st, "Quick Actions", f"{badge('Predict', 'ok')} {badge('Evaluation Lab', 'warn')} {badge('Data & Sources', 'warn')}")
