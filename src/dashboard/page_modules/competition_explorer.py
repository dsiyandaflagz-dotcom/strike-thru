from __future__ import annotations

import pandas as pd

from src.dashboard.assets import get_competition_logo
from src.dashboard.components import badge, card, page_header, safe_dataframe, safe_tabs, warning


TABS = ["Competition Profile", "Top 5 League Tracker", "League Reliability", "Regional Reliability", "Current Season", "Teams in Competition", "Competition Data Coverage"]


def render_competition_explorer(st, config, db_path, tables) -> None:
    del config, db_path
    page_header(st, "Competition Explorer", "League, cup, tournament, and regional reliability.")
    matches = tables.get("matches", pd.DataFrame())
    if matches.empty:
        card(st, "No competition data loaded yet.", "Competition profiles appear after match results are loaded.")
        return
    competitions = sorted(matches["competition"].dropna().astype(str).unique())
    competition = st.selectbox("Competition", competitions, index=0) if hasattr(st, "selectbox") else competitions[0]
    rows = matches[matches["competition"] == competition].copy()
    logo = get_competition_logo(competition)
    draw_rate = float((rows["home_score"] == rows["away_score"]).mean()) if {"home_score", "away_score"}.issubset(rows.columns) else 0.0
    card(st, competition, f"{badge('Profile', 'ok')} {badge('Draw rate ' + format(draw_rate, '.1%'), 'warn')}<br>{logo.warning or 'Competition logo available'}")
    tabs = safe_tabs(st, TABS)
    with tabs[0]:
        safe_dataframe(st, rows.tail(20))
    with tabs[1]:
        tracked = tables.get("tracked_competitions", pd.DataFrame())
        fixtures = tables.get("tracked_fixtures", pd.DataFrame())
        if tracked.empty and fixtures.empty:
            warning(st, "Top-five tracking rows are not loaded yet.")
        else:
            safe_dataframe(st, tracked)
            safe_dataframe(st, fixtures.tail(30))
    with tabs[2]:
        safe_dataframe(st, tables.get("model_evaluations", pd.DataFrame()))
    with tabs[3]:
        safe_dataframe(st, tables.get("feature_rows", pd.DataFrame()).tail(20))
    with tabs[4]:
        safe_dataframe(st, rows.sort_values("date").tail(20))
    with tabs[5]:
        teams = sorted(set(rows["home_team"].dropna().astype(str)).union(set(rows["away_team"].dropna().astype(str))))
        safe_dataframe(st, pd.DataFrame({"team": teams}))
    with tabs[6]:
        safe_dataframe(st, tables.get("source_coverage_matrix", pd.DataFrame()))
