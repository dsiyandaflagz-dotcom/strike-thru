import pytest

from src.data.source_registry import validate_source


def test_blocked_betting_sources_are_rejected() -> None:
    with pytest.raises(ValueError, match="Blocked data source"):
        validate_source("bookmaker_odds_feed")

