"""Placeholder module for future credit-score analytics.

This module is intentionally neutral and will stay empty until evidence-based scoring exists.
"""

from __future__ import annotations

import pandas as pd


def get_credit_scores_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not assign credit."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Credit scores require event data and validated credit logic.",
        "required_data": "events, possessions, players, match_state",
    }])
