"""Safe placeholder for future event-data features.

Real implementation requires timestamped match events such as passes, shots,
pressures, fouls, and cards. This placeholder does not fabricate event signals.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "events",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Event features require timestamped event data.",
        "required_data": ["event_type", "event_time", "team", "player", "location"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
