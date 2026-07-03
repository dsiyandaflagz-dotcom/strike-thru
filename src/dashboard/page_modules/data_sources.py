from __future__ import annotations

from src.dashboard.components import card, page_header, safe_dataframe, safe_tabs
from src.dashboard.services import get_source_coverage_summary, get_visual_asset_coverage


TABS = ["Coverage Overview", "Source Registry", "Fetch Schedule", "Raw Cache", "Feature Provenance", "Missing Data", "Events & Passing", "Positional / Tracking / 360", "News / Transfers / Finance", "Visual Assets"]


def render_data_sources(st, config, db_path, tables) -> None:
    del db_path
    page_header(st, "Data & Sources", "Coverage, provenance, missing data, and visual asset transparency.")
    card(st, "Coverage Overview", str(get_source_coverage_summary(tables)))
    tabs = safe_tabs(st, TABS)
    with tabs[0]:
        safe_dataframe(st, tables.get("source_coverage_matrix", __import__("pandas").DataFrame()))
    with tabs[1]:
        safe_dataframe(st, tables.get("source_registry", __import__("pandas").DataFrame()))
    with tabs[2]:
        safe_dataframe(st, tables.get("source_fetch_schedule", __import__("pandas").DataFrame()))
    with tabs[3]:
        safe_dataframe(st, tables.get("raw_source_files", __import__("pandas").DataFrame()))
    with tabs[4]:
        safe_dataframe(st, tables.get("feature_provenance", __import__("pandas").DataFrame()))
    with tabs[5]:
        safe_dataframe(st, tables.get("feature_availability_by_match", __import__("pandas").DataFrame()))
    with tabs[6]:
        safe_dataframe(st, tables.get("normalized_events", __import__("pandas").DataFrame()).tail(50))
    with tabs[7]:
        safe_dataframe(st, tables.get("live_momentum_snapshots", __import__("pandas").DataFrame()).tail(50))
    with tabs[8]:
        safe_dataframe(st, tables.get("feature_availability_by_team_season", __import__("pandas").DataFrame()))
    with tabs[9]:
        safe_dataframe(st, get_visual_asset_coverage(config))
