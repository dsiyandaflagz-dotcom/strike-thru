from __future__ import annotations

import pandas as pd

from src.data.news_source_registry import validate_news_source


def normalize_team_news(df: pd.DataFrame, source_name: str) -> pd.DataFrame:
    source = validate_news_source(source_name)
    required = {"team", "title", "published_at"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing team news columns: {sorted(missing)}")
    out = df.copy()
    out["source_name"] = source.source_name
    out["source_tier"] = source.source_tier
    out["confidence_label"] = "high" if source.source_tier == "tier_0_official" else "medium" if source.source_tier == "tier_3_manual_csv" else "low"
    return out

