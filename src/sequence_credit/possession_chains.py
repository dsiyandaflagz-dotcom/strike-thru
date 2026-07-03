"""Placeholder module for future possession-chain analytics.

This module is intentionally neutral and does not invent event-level insights.
"""

from __future__ import annotations

import pandas as pd


def get_possession_chain_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not invent possession chains."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Possession chains require timestamped event data.",
        "required_data": "events, timestamps, teams, players",
    }])
