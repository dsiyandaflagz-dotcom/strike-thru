from __future__ import annotations

import pandas as pd

from src.dashboard.assets import get_country_flag, get_team_crest
from src.dashboard.components import badge, card, page_header, safe_dataframe, safe_tabs, warning


TABS = ["Overview", "Elo & Form", "Manager", "Competitions", "Opponent Context", "Squad & Transfers", "News / Context", "Data Coverage"]


def render_team_explorer(st, config, db_path, tables) -> None:
    del config, db_path
    page_header(st, "Team Explorer", "Club and national-team context from sourced local data.")
    matches = tables.get("matches", pd.DataFrame())
    teams = sorted(set(matches.get("home_team", pd.Series(dtype=str)).dropna().astype(str)).union(set(matches.get("away_team", pd.Series(dtype=str)).dropna().astype(str)))) if not matches.empty else []
    if not teams:
        card(st, "No team data loaded yet.", "Load match results to unlock team profiles.")
        return
    team = st.selectbox("Team", teams, index=0) if hasattr(st, "selectbox") else teams[0]
    crest = get_team_crest(team)
    flag = get_country_flag("unknown")
    card(st, team, f"{badge('Data confidence checked', 'warn')}<br>{crest.warning or 'Team crest available'}<br>{flag.warning or 'Country flag available'}")
    tabs = safe_tabs(st, TABS)
    with tabs[0]:
        rows = matches[(matches["home_team"] == team) | (matches["away_team"] == team)].tail(12)
        safe_dataframe(st, rows)
    with tabs[1]:
        ratings = tables.get("current_team_elo", pd.DataFrame())
        forms = tables.get("rolling_form_features", pd.DataFrame())
        safe_dataframe(st, ratings[ratings.get("team", pd.Series(dtype=str)) == team] if not ratings.empty else ratings)
        safe_dataframe(st, forms[forms.get("team", pd.Series(dtype=str)) == team].tail(20) if not forms.empty else forms)
    with tabs[2]:
        manager = tables.get("manager_change_features", pd.DataFrame())
        safe_dataframe(st, manager[manager.get("team", pd.Series(dtype=str)) == team].tail(20) if not manager.empty else manager)
    with tabs[3]:
        safe_dataframe(st, matches[((matches["home_team"] == team) | (matches["away_team"] == team))][["competition", "country"]].drop_duplicates())
    with tabs[4]:
        warning(st, "Opponent matchup profiles appear only when source-backed context exists.")
    with tabs[5]:
        warning(st, "Squad and transfer context unavailable unless sourced snapshots exist.")
    with tabs[6]:
        warning(st, "News context uses evidence-backed weak signals only when source rows exist.")
    with tabs[7]:
        safe_dataframe(st, tables.get("feature_availability_by_team_season", pd.DataFrame()))

