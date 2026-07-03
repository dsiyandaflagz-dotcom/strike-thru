from __future__ import annotations

import pandas as pd


def manager_profile(matches_under_manager: pd.DataFrame, as_of_date: str) -> dict[str, object]:
    df = matches_under_manager.copy()
    if not df.empty and "date" in df:
        df = df[pd.to_datetime(df["date"], errors="coerce") < pd.to_datetime(as_of_date)]
    count = len(df)
    return {
        "matches_before_as_of": count,
        "small_sample_warning": "Manager context has small sample." if count < 10 else "",
        "confidence_label": "low" if count < 10 else "medium",
    }

