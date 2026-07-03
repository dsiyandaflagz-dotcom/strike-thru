"""Safe placeholder for future player rating features.

Real implementation requires reliable player identifiers, appearances, minutes,
lineups, substitutions, and match outcomes. This placeholder does not estimate
player quality or invent player ratings.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "player_ratings",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Player ratings require player IDs, minutes, lineups, and match history.",
        "required_data": ["players", "lineups", "minutes", "substitutions", "match_results"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
