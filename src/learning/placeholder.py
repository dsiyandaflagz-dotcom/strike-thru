"""Safe placeholder for future learning orchestration.

Real implementation requires validated backtests and model registry data. This
placeholder does not auto-promote or modify models.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "learning",
        "enabled": False,
        "neutral_value": None,
        "missing_data_warning": "Learning orchestration requires walk-forward reports and model registry data.",
        "required_data": ["backtest_reports", "model_registry", "phase_gates"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
