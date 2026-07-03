from __future__ import annotations

import pandas as pd

from .team_news_loader import normalize_team_news


def load_guardian_like_items(items: list[dict]) -> pd.DataFrame:
    return normalize_team_news(pd.DataFrame(items), "guardian_open_platform")

