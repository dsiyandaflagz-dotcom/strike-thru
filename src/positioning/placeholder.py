"""Safe placeholder for future positioning features.

Real implementation requires tracking data or event locations. This placeholder
does not infer formations, spacing, or positioning quality.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "positioning",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Positioning requires tracking data or reliable event coordinates.",
        "required_data": ["player_locations", "event_locations", "timestamps"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
