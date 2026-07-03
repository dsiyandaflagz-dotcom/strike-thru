"""Placeholder module for future coach-profile analytics.

This module is intentionally neutral and does not assume tactical behavior.
"""

from __future__ import annotations

import pandas as pd


def get_coach_profile_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not infer coach strategy."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Coach profiles require manager history, lineups, formations, and events.",
        "required_data": "coaches, lineups, formations, events",
    }])
