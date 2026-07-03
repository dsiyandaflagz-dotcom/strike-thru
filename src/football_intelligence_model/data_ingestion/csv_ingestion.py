from __future__ import annotations

from pathlib import Path
import pandas as pd


def load_matches_csv(csv_path: str | Path) -> pd.DataFrame:
    """Load a basic match CSV file with expected columns."""
    df = pd.read_csv(csv_path)
    required_columns = {"date", "home_team",
                        "away_team", "home_goals", "away_goals"}
    missing = required_columns.difference(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "home_team", "away_team"])
    df["home_goals"] = pd.to_numeric(df["home_goals"], errors="coerce")
    df["away_goals"] = pd.to_numeric(df["away_goals"], errors="coerce")
    return df.reset_index(drop=True)
