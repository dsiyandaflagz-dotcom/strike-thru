from __future__ import annotations

import pandas as pd


def build_explanation(features: pd.DataFrame) -> str:
    """Create a simple explanation based on Elo and form inputs."""
    if features.empty:
        return "No match features available yet."
    row = features.iloc[-1]
    elo_diff = float(row["home_elo_diff"])
    form_diff = float(row["home_form_diff"])
    if elo_diff > 0 and form_diff > 0:
        return "The home team is favoured because its Elo rating and recent form are both stronger than the away side."
    if elo_diff < 0 and form_diff < 0:
        return "The away team is favoured because its Elo rating and recent form are both stronger than the home side."
    return "The match is relatively balanced, with the outcome depending on the gap between Elo rating and recent form."
