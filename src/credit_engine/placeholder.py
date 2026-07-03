"""Safe placeholder for future post-match credit reports.

Real implementation requires event data and possession context for rich reports.
This placeholder does not assign credit or blame.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "credit_engine",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Rich credit reports require event data, possessions, and validated credit logic.",
        "required_data": ["events", "possessions", "players", "match_state"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
