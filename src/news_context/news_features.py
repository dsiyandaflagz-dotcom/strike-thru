"""Placeholder module for future news-context features.

This module is intentionally neutral and avoids unsupported news-based claims.
"""

from __future__ import annotations

import pandas as pd


def get_news_features_placeholder() -> pd.DataFrame:
    """Return a neutral placeholder that does not infer news signals."""
    return pd.DataFrame([{
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "News features require timestamped sources and validated extraction.",
        "required_data": "articles, published_at, sources, entities",
    }])
