from __future__ import annotations

from typing import Any

import pandas as pd

from src.dashboard.assets import resolve_brand_asset


def markdown(streamlit, body: str, unsafe: bool = True) -> None:
    if hasattr(streamlit, "markdown"):
        streamlit.markdown(body, unsafe_allow_html=unsafe)
    elif hasattr(streamlit, "write"):
        streamlit.write(body)


def page_header(streamlit, title: str, subtitle: str) -> None:
    markdown(streamlit, f"<h1 class='strike-page-title'>{title}</h1><div class='strike-subtitle'>{subtitle}</div>")


def card(streamlit, title: str, body: str = "") -> None:
    markdown(streamlit, f"<div class='strike-card'><h3>{title}</h3>{body}</div>")


def metric_card(streamlit, label: str, value: Any, status: str = "") -> None:
    status_class = f" {status}" if status else ""
    markdown(streamlit, f"<div class='strike-card{status_class}'><div class='strike-metric-label'>{label}</div><div class='strike-metric-value'>{value}</div></div>")


def badge(text: str, status: str = "") -> str:
    return f"<span class='strike-badge {status}'>{text}</span>"


def safe_dataframe(streamlit, frame: pd.DataFrame) -> None:
    if frame.empty:
        if hasattr(streamlit, "info"):
            streamlit.info("No rows available.")
        return
    if hasattr(streamlit, "dataframe"):
        streamlit.dataframe(frame, use_container_width=True)
    elif hasattr(streamlit, "write"):
        streamlit.write(frame)


def safe_tabs(streamlit, names: list[str]):
    if hasattr(streamlit, "tabs"):
        return streamlit.tabs(names)
    return [streamlit for _ in names]


def safe_columns(streamlit, count: int):
    if hasattr(streamlit, "columns"):
        return streamlit.columns(count)
    return [streamlit for _ in range(count)]


def render_brand(streamlit, config: dict[str, Any]) -> None:
    branding = config.get("branding", {})
    app_name = branding.get("app_name", "Strike-Thru")
    tagline = branding.get("tagline", "The scores you need")
    logo = resolve_brand_asset(branding.get("logo_dark_path"), fallback_text=f"{app_name}\n{tagline}")
    sidebar = getattr(streamlit, "sidebar", streamlit)
    if logo.exists and branding.get("show_branding_logo", True) and hasattr(sidebar, "image"):
        sidebar.image(str(logo.path), width=238)
    else:
        markdown(sidebar, f"<div class='strike-brand-text'><div class='strike-brand-name'>{app_name}</div><div class='strike-brand-tagline'>{tagline}</div></div>")


def render_sidebar(streamlit, config: dict[str, Any], page_registry: list[dict[str, Any]]) -> str:
    sidebar = getattr(streamlit, "sidebar", streamlit)
    render_brand(streamlit, config)
    state = getattr(streamlit, "session_state", {})
    if "active_page" not in state:
        state["active_page"] = page_registry[0]["page_id"]
    for page in page_registry:
        label = page["display_name"]
        if page["page_id"] == state.get("active_page"):
            markdown(sidebar, f"<div class='strike-nav-active'>{label}</div>")
        elif hasattr(sidebar, "button") and sidebar.button(label, key=f"nav_{page['page_id']}", use_container_width=True):
            state["active_page"] = page["page_id"]
    advanced = False
    if hasattr(sidebar, "toggle"):
        advanced = bool(sidebar.toggle("Advanced mode", value=False))
    state["advanced_mode"] = advanced
    card(sidebar, "System status", badge("All Systems Operational", "ok"))
    return state.get("active_page", page_registry[0]["page_id"])


def warning(streamlit, message: str) -> None:
    if hasattr(streamlit, "warning"):
        streamlit.warning(message)
    else:
        markdown(streamlit, f"<div class='strike-card'>{message}</div>")
