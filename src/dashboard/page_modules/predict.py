from __future__ import annotations

import pandas as pd

from src.dashboard.assets import get_competition_logo, get_team_crest
from src.dashboard.components import badge, card, metric_card, page_header, safe_columns, safe_dataframe, safe_tabs, warning
from src.dashboard.services import (
    get_active_competitions,
    get_fixtures,
    get_live_match_state,
    get_match_context,
    get_match_data_coverage,
    get_match_key_reasons,
    get_prediction_readiness,
    predict_selected_match,
)


PREDICT_MODES = ["Select from fixtures", "Build custom match"]
PREDICT_SECTION_ORDER = [
    "date/as_of_date",
    "active_competitions",
    "fixture_list",
    "selected_match",
    "selected_match_context",
    "prediction",
    "prediction_tabs",
]
PREDICTION_TABS = [
    "Key Reasons",
    "Team Comparison",
    "Match Context",
    "Competition Context",
    "Squads / Lineups",
    "Live Context",
    "Data Coverage",
    "Model Diagnostics",
]


def render_predict(st, config, db_path, tables) -> None:
    del db_path
    page_header(st, "Predict", "Select a fixture first, then inspect context, probabilities, and diagnostics.")
    mode = st.selectbox("Prediction flow", PREDICT_MODES, index=0) if hasattr(st, "selectbox") else PREDICT_MODES[0]
    as_of_date = st.date_input("Date / as_of_date", value=pd.Timestamp.today().date()) if hasattr(st, "date_input") else pd.Timestamp.today().date()

    if mode == "Build custom match":
        _render_custom_match(st, config, tables)
        return

    filters = {"status": "all"}
    competitions = get_active_competitions(as_of_date, filters, tables)
    card(st, "Active Competitions", "Competitions appear from loaded local fixtures and coverage records.")
    safe_dataframe(st, competitions.head(10))
    fixtures = get_fixtures(as_of_date, status="all", tables=tables)
    if fixtures.empty:
        card(st, "No fixtures available", "No verified fixture source is loaded for this date. Current or live games are not invented.")
        return

    fixture_options = [f"{row.match_id}: {row.home_team} vs {row.away_team} ({row.competition})" for row in fixtures.itertuples()]
    selected_label = st.selectbox("Fixture list", fixture_options, index=0) if hasattr(st, "selectbox") else fixture_options[0]
    selected_match_id = selected_label.split(":", 1)[0]
    readiness = get_prediction_readiness(selected_match_id, tables)
    card(st, "Selected Match", f"{badge(readiness['label'], 'ok' if readiness['label'] == 'Ready' else 'warn')}")

    context = get_match_context(selected_match_id, as_of_date, tables)
    _render_selected_match_context(st, context)
    _render_tracking_context(st, selected_match_id, tables)
    prediction = predict_selected_match(selected_match_id, as_of_date, config, tables)
    _render_prediction(st, prediction)
    _render_prediction_tabs(st, selected_match_id, context, prediction, tables)


def _render_selected_match_context(st, context: dict) -> None:
    if not context.get("available"):
        warning(st, "; ".join(context.get("warnings", ["Match context unavailable."])))
        return
    home_crest = get_team_crest(context.get("home_team"))
    away_crest = get_team_crest(context.get("away_team"))
    competition_logo = get_competition_logo(context.get("competition"))
    body = (
        f"{badge(context.get('competition'), 'ok')} {badge(context.get('country'), 'warn')} "
        f"{badge('Neutral' if context.get('neutral') else 'Home/Away', 'ok')}<br>"
        f"<strong>{context.get('home_team')}</strong> vs <strong>{context.get('away_team')}</strong><br>"
        f"Date: {context.get('date')}<br>Venue: {context.get('venue')}<br>Status: {context.get('status')}<br>"
        f"Asset status: {home_crest.warning or 'home crest available'}; {away_crest.warning or 'away crest available'}; {competition_logo.warning or 'competition logo available'}"
    )
    card(st, "Selected Match Context", body)


def _render_tracking_context(st, match_id, tables) -> None:
    state = tables.get("match_tracking_state", pd.DataFrame())
    live = tables.get("live_match_snapshots", pd.DataFrame())
    state_row = {}
    if not state.empty and "match_id" in state:
        rows = state[state["match_id"].astype(str) == str(match_id)]
        if not rows.empty:
            state_row = rows.tail(1).iloc[0].to_dict()
    live_rows = live[live["match_id"].astype(str) == str(match_id)] if not live.empty and "match_id" in live else pd.DataFrame()
    latest_live = live_rows.sort_values("fetched_at").tail(1).iloc[0].to_dict() if not live_rows.empty else {}
    body = (
        f"Lifecycle phase: {state_row.get('lifecycle_phase', 'not tracked')}<br>"
        f"Source confidence: {state_row.get('source_confidence_label', latest_live.get('confidence_label', 'none'))}<br>"
        f"Live data tier: {'Tier 0' if not latest_live else 'Tier 1+'}<br>"
        f"Last updated: {state_row.get('updated_at', latest_live.get('fetched_at', 'Missing'))}<br>"
        f"Data latency: {latest_live.get('latency_seconds', 'Missing')}<br>"
        f"Missing-data warnings: {state_row.get('missing_data_warnings_json', '[]')}"
    )
    card(st, "Tracking Context", body)


def _render_prediction(st, prediction: dict) -> None:
    card(st, "Prediction", "Probabilities are model outputs; visual assets never change them.")
    columns = safe_columns(st, 3)
    metric_card(columns[0], "Home win probability", f"{float(prediction.get('home_win_probability', 0.0)):.1%}")
    metric_card(columns[1], "Draw probability", f"{float(prediction.get('draw_probability', 0.0)):.1%}")
    metric_card(columns[2], "Away win probability", f"{float(prediction.get('away_win_probability', 0.0)):.1%}")
    columns = safe_columns(st, 3)
    metric_card(columns[0], "Expected home goals", f"{float(prediction.get('expected_goals_home', 0.0)):.2f}")
    metric_card(columns[1], "Expected away goals", f"{float(prediction.get('expected_goals_away', 0.0)):.2f}")
    metric_card(columns[2], "Most likely score", prediction.get("most_likely_score", "Unavailable"))
    for item in prediction.get("missing_data_warnings", []) or []:
        warning(st, item)


def _render_prediction_tabs(st, match_id, context, prediction, tables) -> None:
    tabs = safe_tabs(st, PREDICTION_TABS)
    with tabs[0]:
        reasons = prediction.get("key_reasons") or get_match_key_reasons(match_id, None, tables)
        safe_dataframe(st, pd.DataFrame({"reason": reasons}))
    with tabs[1]:
        safe_dataframe(st, tables.get("feature_rows", pd.DataFrame()).tail(10))
    with tabs[2]:
        safe_dataframe(st, pd.DataFrame([context]))
    with tabs[3]:
        safe_dataframe(st, tables.get("model_evaluations", pd.DataFrame()).tail(20))
    with tabs[4]:
        lineups = tables.get("event_lineups", pd.DataFrame())
        if lineups.empty:
            warning(st, "Confirmed lineups or squad snapshots are unavailable.")
        else:
            safe_dataframe(st, lineups.tail(20))
    with tabs[5]:
        live_state = get_live_match_state(match_id, tables)
        if not live_state.get("available"):
            warning(st, "; ".join(live_state.get("warnings", [])))
        else:
            safe_dataframe(st, pd.DataFrame([live_state]))
    with tabs[6]:
        safe_dataframe(st, get_match_data_coverage(match_id, tables))
    with tabs[7]:
        safe_dataframe(st, tables.get("model_registry", pd.DataFrame()).tail(20))


def _render_custom_match(st, config, tables) -> None:
    warning(st, "Custom match mode may have lower context confidence because it is not selected from a verified fixture.")
    teams = sorted(set(tables.get("matches", pd.DataFrame()).get("home_team", pd.Series(dtype=str)).dropna().astype(str)).union(
        set(tables.get("matches", pd.DataFrame()).get("away_team", pd.Series(dtype=str)).dropna().astype(str))
    )) or ["Team A", "Team B"]
    home = st.selectbox("Home team", teams, index=0) if hasattr(st, "selectbox") else teams[0]
    away = st.selectbox("Away team", teams, index=min(1, len(teams) - 1)) if hasattr(st, "selectbox") else teams[-1]
    neutral = st.checkbox("Neutral venue", value=False) if hasattr(st, "checkbox") else False
    prediction = {
        "home_win_probability": 0.0,
        "draw_probability": 0.0,
        "away_win_probability": 0.0,
        "expected_goals_home": 0.0,
        "expected_goals_away": 0.0,
        "most_likely_score": "Run prediction",
        "missing_data_warnings": ["Custom context must pass source registry and feature provenance checks."],
    }
    del config, home, away, neutral
    _render_prediction(st, prediction)
