import pandas as pd

from src.ingestion.manual_news_csv_loader import load_manual_news_csv


def test_manual_news_csv_loader(tmp_path) -> None:
    path = tmp_path / "news.csv"
    pd.DataFrame([{"team": "A", "title": "Official update", "published_at": "2026-07-01"}]).to_csv(path, index=False)
    loaded = load_manual_news_csv(path)
    assert loaded.loc[0, "source_tier"] == "tier_3_manual_csv"

