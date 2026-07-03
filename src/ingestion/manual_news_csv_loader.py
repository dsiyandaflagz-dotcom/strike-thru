from __future__ import annotations

from pathlib import Path

import pandas as pd

from .team_news_loader import normalize_team_news


def load_manual_news_csv(path: str | Path) -> pd.DataFrame:
    return normalize_team_news(pd.read_csv(path), "manual_csv")

