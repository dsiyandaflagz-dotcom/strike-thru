"""Safe placeholder for future news and injury context features.

Real implementation requires timestamped articles, source metadata, and
validated extraction. This placeholder does not infer news or injury signals.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "news_context",
        "enabled": False,
        "neutral_value": 0.0,
        "missing_data_warning": "News context requires timestamped sources and validated extraction.",
        "required_data": ["article_title", "published_at", "source", "team_or_player_entities"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
