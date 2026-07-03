"""Placeholder module for future player profile analytics.

This module is intentionally neutral and does not invent player-level insights.
"""

from __future__ import annotations

import pandas as pd


def get_player_profile_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not invent player insights."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Player profiles require player IDs, minutes, and validated player data.",
        "required_data": "players, minutes, appearances",
    }])
