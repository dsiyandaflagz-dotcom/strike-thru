from __future__ import annotations

import pandas as pd


def parse_news_events(news_items: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
    if news_items.empty:
        return pd.DataFrame(columns=["team", "event_type", "confidence_label", "warning"])
    df = news_items.copy()
    df["published_at"] = pd.to_datetime(df["published_at"], errors="coerce")
    df = df[df["published_at"] <= pd.to_datetime(as_of_date)].copy()
    df["event_type"] = df["title"].astype(str).str.lower().map(lambda text: "rumour" if "rumour" in text or "linked" in text else "context_note")
    df["confidence_label"] = df.apply(lambda row: "weak" if row["event_type"] == "rumour" else row.get("confidence_label", "low"), axis=1)
    df["warning"] = df["event_type"].map(lambda event: "Rumours have weak or no direct model effect." if event == "rumour" else "")
    return df

