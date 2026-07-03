import pandas as pd

from src.features.current_year_context import current_year_context, filter_known_by_as_of_date


def test_current_year_context_does_not_use_future_matches() -> None:
    matches = pd.DataFrame([
        {"date": "2026-01-01", "competition": "Known"},
        {"date": "2026-12-31", "competition": "Future"},
    ])
    known = filter_known_by_as_of_date(matches, "2026-07-02")
    summary = current_year_context(matches, "2026-07-02")
    assert len(known) == 1
    assert summary["known_match_count"] == 1

