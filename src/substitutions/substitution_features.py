"""Placeholder module for future substitution feature engineering.

This module is intentionally neutral and will stay empty until reliable data exists.
"""

from __future__ import annotations

import pandas as pd


def get_substitution_features_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not invent substitution features."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Substitution features require substitution events and player minutes.",
        "required_data": "substitutions, minutes, players",
    }])
