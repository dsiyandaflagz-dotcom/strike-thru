"""Safe placeholder for future momentum features.

Real implementation requires live or timestamped event data. This placeholder
returns neutral momentum and a missing-data warning.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "momentum",
        "enabled": False,
        "neutral_momentum": 0.0,
        "missing_data_warning": "Momentum requires live or timestamped event data.",
        "required_data": ["match_clock", "events", "possession_sequences"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
