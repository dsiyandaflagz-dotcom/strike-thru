from __future__ import annotations

import pandas as pd

from .context_quality import context_quality_report


def league_quality_report(predictions: pd.DataFrame) -> pd.DataFrame:
    return context_quality_report(predictions, "league")

