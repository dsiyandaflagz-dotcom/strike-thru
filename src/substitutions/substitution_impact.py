"""Placeholder module for future substitution impact analytics.

This module is intentionally neutral and does not infer effects without evidence.
"""

from __future__ import annotations

import pandas as pd


def get_substitution_impact_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not infer substitution impact."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Substitution impact requires match-state and post-substitution event data.",
        "required_data": "substitutions, score_state, events_after_substitution",
    }])
