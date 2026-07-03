"""Placeholder module for future substitution strategy analytics.

This module is intentionally neutral and does not invent tactical reasoning.
"""

from __future__ import annotations

import pandas as pd


def get_substitution_strategy_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not infer strategy."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Substitution strategy requires substitutions and match-state context.",
        "required_data": "substitutions, minutes, score_state, events",
    }])
