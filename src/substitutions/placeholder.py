"""Safe placeholder for future substitution-impact features.

Real implementation requires substitutions, match state at substitution time,
minutes, and post-substitution event context. This placeholder does not infer
substitution impact.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "substitutions",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "Substitution impact requires substitution events and match-state context.",
        "required_data": ["substitutions", "minutes", "score_state", "events_after_substitution"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
