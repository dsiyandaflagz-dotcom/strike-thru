"""Placeholder module for future chance-chain credit analytics.

This module is intentionally neutral and does not infer unseen game states.
"""

from __future__ import annotations

import pandas as pd


def get_chance_chain_credit_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not assign chance-chain credit."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Chance-chain credit requires possession chains and event outcomes.",
        "required_data": "events, possessions, shots, players",
    }])
