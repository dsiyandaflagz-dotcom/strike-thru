"""Safe placeholder for future sequence-credit features.

Real implementation requires event sequences and possession chains. This
placeholder does not assign credit to players or teams.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "sequence_credit",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Sequence credit requires possession chains and event data.",
        "required_data": ["events", "possessions", "timestamps", "players"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
