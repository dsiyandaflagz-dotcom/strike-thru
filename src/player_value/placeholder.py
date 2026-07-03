"""Safe placeholder for future player value features.

Real implementation requires player identity, minutes, context-adjusted
performance, and validation. This placeholder does not estimate player value.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "player_value",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Player value requires validated player-level performance and minutes data.",
        "required_data": ["players", "minutes", "events", "team_context", "validation_targets"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
