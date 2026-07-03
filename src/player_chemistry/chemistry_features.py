"""Placeholder module for future chemistry feature engineering.

This module is intentionally neutral and avoids fake chemistry claims.
"""

from __future__ import annotations

import pandas as pd


def get_chemistry_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not invent chemistry."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Chemistry requires lineups, shared minutes, and interaction data.",
        "required_data": "lineups, minutes_together, pass_networks",
    }])
