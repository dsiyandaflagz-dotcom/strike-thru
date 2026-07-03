from __future__ import annotations

from pathlib import Path

import pandas as pd

from .line_breaking_passes import build_line_breaking_pass_features
from .passing_features import build_passing_features


def build_player_progression_profile(db_path: str | Path) -> pd.DataFrame:
    """Combine sourced passing and line-breaking rates into a progression profile."""
    passing = build_passing_features(db_path)
    line_breaking = build_line_breaking_pass_features(db_path)
    if passing.empty or line_breaking.empty or "feature_disabled" in passing.columns and bool(passing.iloc[0].get("feature_disabled", False)):
        return pd.DataFrame([{
            "feature_disabled": True,
            "missing_data_warning": "progression profile disabled; pass evidence missing",
            "confidence_label": "none",
        }])
    merged = passing.merge(
        line_breaking[["match_id", "player_id", "player_line_breaking_pass_rate", "confidence_label"]],
        on=["match_id", "player_id"],
        how="left",
        suffixes=("", "_line_breaking"),
    )
    merged["player_progression_profile_score"] = (
        merged["player_progressive_pass_rate"].fillna(0.0) * 0.45
        + merged["player_final_third_entry_rate"].fillna(0.0) * 0.35
        + merged["player_line_breaking_pass_rate"].fillna(0.0) * 0.20
    )
    return merged

