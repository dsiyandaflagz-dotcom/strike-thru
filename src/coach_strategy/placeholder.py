"""Safe placeholder for future coach-strategy features.

Real implementation requires historical manager/team context, tactical data,
and validation. This placeholder does not infer coach strategy.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "coach_strategy",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Coach strategy requires manager history, lineups, formations, and events.",
        "required_data": ["coaches", "lineups", "formations", "events", "manager_tenure"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
