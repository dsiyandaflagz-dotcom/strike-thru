"""Placeholder module for future pass-network analytics.

This module is intentionally neutral and does not invent player or team chemistry metrics.
"""

from __future__ import annotations

import pandas as pd


def get_pass_network_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not invent pass networks."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Pass networks require event-level pass data.",
        "required_data": "passes, players, timestamps, teams",
    }])
