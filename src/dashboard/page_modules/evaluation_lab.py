from __future__ import annotations

from src.dashboard.components import card, metric_card, page_header, safe_columns, safe_dataframe, safe_tabs, warning
from src.dashboard.services import get_evaluation_summary, get_model_health_summary


TABS = ["Overview", "Walk-forward Backtest", "Model Evaluation", "Prediction Quality by Context", "Calibration", "Drift", "Ablation", "Model Health"]


def render_evaluation_lab(st, config, db_path, tables) -> None:
    del config, db_path
    page_header(st, "Evaluation Lab", "Model quality, calibration, drift, ablation, and health.")
    summary = get_evaluation_summary(tables)
    health = get_model_health_summary(tables)
    columns = safe_columns(st, 4)
    metric_card(columns[0], "Brier score", summary["brier_score"])
    metric_card(columns[1], "Log loss", summary["log_loss"])
    metric_card(columns[2], "Calibration", summary["calibration"])
    metric_card(columns[3], "Model health", health["health"])
    tabs = safe_tabs(st, TABS)
    with tabs[0]:
        card(st, "Overview", "Chronological validation reports appear here when generated.")
    with tabs[1]:
        safe_dataframe(st, tables.get("walk_forward_predictions", __import__("pandas").DataFrame()).tail(50))
    with tabs[2]:
        safe_dataframe(st, tables.get("model_evaluations", __import__("pandas").DataFrame()))
    with tabs[3]:
        safe_dataframe(st, tables.get("feature_rows", __import__("pandas").DataFrame()).tail(50))
    with tabs[4]:
        warning(st, "Calibration curves appear after evaluation reports are generated.")
    with tabs[5]:
        warning(st, "Drift reports appear after drift monitoring runs.")
    with tabs[6]:
        warning(st, "Ablation reports appear after ablation runs.")
    with tabs[7]:
        safe_dataframe(st, tables.get("model_registry", __import__("pandas").DataFrame()))

