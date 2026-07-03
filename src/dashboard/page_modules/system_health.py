from __future__ import annotations

from src.dashboard.components import badge, card, page_header, safe_dataframe, safe_tabs
from src.dashboard.services import get_model_health_summary, get_tracking_health_summary


TABS = ["Optimizer Status", "Evo-Dev Overview", "BO Selector", "NicheBO Benchmark", "Run History", "Advanced Modules"]


def render_system_health(st, config, db_path, tables) -> None:
    del db_path
    page_header(st, "System Health", "Platform, optimizer, Evo-Dev, selector, and run health.")
    health = get_model_health_summary(tables)
    tracking = get_tracking_health_summary(tables)
    card(st, "Optimizer Status", f"{badge('All Systems Operational', 'ok')}<br>Champion model: {health['champion_model']}<br>Feature rows: {health['feature_rows']}<br>Tracking scheduler rows: {tracking['scheduler_rows']}<br>Last successful fetch: {tracking['last_successful_fetch']}")
    advanced_mode = bool(getattr(st, "session_state", {}).get("advanced_mode", False))
    visible_tabs = TABS if advanced_mode else ["Optimizer Status", "Evo-Dev Overview", "Run History"]
    tabs = safe_tabs(st, visible_tabs)
    with tabs[0]:
        safe_dataframe(st, tables.get("model_registry", __import__("pandas").DataFrame()))
    with tabs[1]:
        card(st, "Evo-Dev Overview", "Evo-Dev is a system-improvement layer only. Protected hubs remain guarded.")
    if len(tabs) > 2 and visible_tabs[2] == "Run History":
        with tabs[2]:
            safe_dataframe(st, tables.get("model_evaluations", __import__("pandas").DataFrame()))
    elif len(tabs) > 2:
        with tabs[2]:
            card(st, "BO Selector", f"Default optimizer: {config.get('default_optimizer', 'evo_dev_delayed_bo')}. Selector does not predict matches directly.")
        with tabs[3]:
            card(st, "NicheBO Benchmark", "Benchmark rows appear after optimizer comparison runs.")
        with tabs[4]:
            safe_dataframe(st, tables.get("model_evaluations", __import__("pandas").DataFrame()))
        with tabs[5]:
            card(st, "Advanced Modules", f"Live monitor status: {tracking['live_matches_detected']} live snapshots; stale feeds: {tracking['stale_live_feeds']}. Advanced module details remain hidden unless enabled and sourced.")
