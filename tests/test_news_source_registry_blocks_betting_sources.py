import pytest

from src.data.news_source_registry import validate_news_source


def test_news_source_registry_blocks_betting_sources() -> None:
    with pytest.raises(ValueError, match="Blocked news/context source"):
        validate_news_source("best_odds_news")

