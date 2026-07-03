from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from typing import Any

import yaml

try:  # pragma: no cover - import availability is covered by dashboard tests.
    import streamlit as st
except Exception:  # pragma: no cover
    st = None

from src.dashboard.assets import resolve_brand_asset
from src.dashboard.components import render_sidebar
from src.dashboard.page_modules.competition_explorer import render_competition_explorer
from src.dashboard.page_modules.data_sources import render_data_sources
from src.dashboard.page_modules.evaluation_lab import render_evaluation_lab
from src.dashboard.page_modules.home import render_home
from src.dashboard.page_modules.predict import render_predict
from src.dashboard.page_modules.system_health import render_system_health
from src.dashboard.page_modules.team_explorer import render_team_explorer
from src.dashboard.services import get_database_path, read_dashboard_tables
from src.dashboard.styles import load_css


PAGE_REGISTRY = [
    {"page_id": "home", "display_name": "Home", "icon": "Home", "order": 1, "handler_function": render_home, "visibility": "visible"},
    {"page_id": "predict", "display_name": "Predict", "icon": "Target", "order": 2, "handler_function": render_predict, "visibility": "visible"},
    {"page_id": "team_explorer", "display_name": "Team Explorer", "icon": "Shield", "order": 3, "handler_function": render_team_explorer, "visibility": "visible"},
    {"page_id": "competition_explorer", "display_name": "Competition Explorer", "icon": "Trophy", "order": 4, "handler_function": render_competition_explorer, "visibility": "visible"},
    {"page_id": "evaluation_lab", "display_name": "Evaluation Lab", "icon": "Chart", "order": 5, "handler_function": render_evaluation_lab, "visibility": "visible"},
    {"page_id": "data_sources", "display_name": "Data & Sources", "icon": "Database", "order": 6, "handler_function": render_data_sources, "visibility": "visible"},
    {"page_id": "system_health", "display_name": "System Health", "icon": "Pulse", "order": 7, "handler_function": render_system_health, "visibility": "visible"},
]

PAGES = [page["display_name"] for page in PAGE_REGISTRY]
PAGE_IDS = [page["page_id"] for page in PAGE_REGISTRY]


def load_config(config_path: str | Path = "configs/default.yaml") -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_page_registry() -> list[dict[str, Any]]:
    return sorted(PAGE_REGISTRY, key=lambda page: int(page["order"]))


def render_page(page_id: str, streamlit, config: dict[str, Any], db_path: Path, tables: dict[str, Any]) -> None:
    page = next((item for item in PAGE_REGISTRY if item["page_id"] == page_id or item["display_name"] == page_id), None)
    if page is None:
        page = PAGE_REGISTRY[0]
    page["handler_function"](streamlit, config, db_path, tables)


def main(config_path: str | Path = "configs/default.yaml") -> None:
    if st is None:
        raise RuntimeError("Streamlit is required to run the dashboard.")
    config = load_config(config_path)
    config["_config_path"] = str(config_path)
    db_path = get_database_path(config)
    tables = read_dashboard_tables(db_path)
    branding = config.get("branding", {})
    favicon = resolve_brand_asset(branding.get("favicon_path", ""), fallback_text="")
    page_icon = str(favicon.path) if favicon.exists else None
    st.set_page_config(page_title="Strike-Thru", page_icon=page_icon, layout="wide", initial_sidebar_state="expanded")
    load_css(st)
    active_page = render_sidebar(st, config, get_page_registry())
    render_page(active_page, st, config, db_path, tables)


if __name__ == "__main__":
    main()


