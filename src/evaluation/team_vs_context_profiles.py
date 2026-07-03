from __future__ import annotations

from pathlib import Path

import pandas as pd


def team_vs_context_profiles(matches: pd.DataFrame, context_column: str = "country") -> pd.DataFrame:
    if matches.empty:
        return pd.DataFrame(columns=["team", context_column, "match_count"])
    home = matches.rename(columns={"home_team": "team"})[["team", context_column]]
    away = matches.rename(columns={"away_team": "team"})[["team", context_column]]
    return pd.concat([home, away]).groupby(["team", context_column]).size().reset_index(name="match_count")


def write_team_vs_context_profiles(matches: pd.DataFrame, path: str | Path = "reports/team_vs_context_profiles.csv") -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    team_vs_context_profiles(matches).to_csv(target, index=False)

