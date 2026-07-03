"""Safe placeholder for future player chemistry features.

Real implementation requires lineups, minutes together, event interactions, and
validated targets. This placeholder does not invent chemistry metrics.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "player_chemistry",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Player chemistry requires lineups, shared minutes, and interaction data.",
        "required_data": ["lineups", "minutes_together", "pass_networks", "validated_targets"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
