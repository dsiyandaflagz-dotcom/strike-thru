from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def filter_known_by_as_of_date(frame: pd.DataFrame, as_of_date: str, date_column: str = "date") -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    df = frame.copy()
    df[date_column] = pd.to_datetime(df[date_column], errors="coerce")
    cutoff = pd.to_datetime(as_of_date)
    return df[df[date_column] <= cutoff].copy()


def current_year_context(matches: pd.DataFrame, as_of_date: str) -> dict[str, Any]:
    known = filter_known_by_as_of_date(matches, as_of_date)
    year = pd.to_datetime(as_of_date).year
    current = known[pd.to_datetime(known["date"], errors="coerce").dt.year == year] if not known.empty else known
    return {
        "as_of_date": as_of_date,
        "known_match_count": int(len(current)),
        "competition_count": int(current.get("competition", pd.Series(dtype=str)).nunique()) if not current.empty else 0,
        "warning": "" if not current.empty else "Current-year data incomplete or missing.",
    }


def write_current_year_context_coverage(matches: pd.DataFrame, as_of_date: str, path: str | Path = "reports/current_year_context_coverage.md") -> None:
    summary = current_year_context(matches, as_of_date)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f"# Current-Year Context Coverage\n\nAs of: {summary['as_of_date']}\nKnown matches: {summary['known_match_count']}\nWarning: {summary['warning']}\n",
        encoding="utf-8",
    )

