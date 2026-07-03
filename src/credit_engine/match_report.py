"""Placeholder module for future match-report generation.

This module is intentionally neutral and does not fabricate explanations from missing data.
"""

from __future__ import annotations

import pandas as pd


def get_match_report_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not fabricate reports."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": None,
        "missing_data_warning": "Rich match reports require event data and possession context.",
        "required_data": "events, possessions, match_state",
    }])
