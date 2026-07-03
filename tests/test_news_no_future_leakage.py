import pandas as pd

from src.features.news_event_parser import parse_news_events


def test_news_no_future_leakage() -> None:
    news = pd.DataFrame([
        {"team": "A", "title": "Past update", "published_at": "2026-07-01"},
        {"team": "A", "title": "Future update", "published_at": "2026-07-03"},
    ])
    parsed = parse_news_events(news, "2026-07-02")
    assert len(parsed) == 1
    assert parsed.iloc[0]["title"] == "Past update"

