from __future__ import annotations

from pathlib import Path

import pandas as pd


def team_competition_profiles(matches: pd.DataFrame) -> pd.DataFrame:
    if matches.empty:
        return pd.DataFrame(columns=["team", "competition", "match_count"])
    home = matches.rename(columns={"home_team": "team"})[["team", "competition"]]
    away = matches.rename(columns={"away_team": "team"})[["team", "competition"]]
    return pd.concat([home, away]).groupby(["team", "competition"]).size().reset_index(name="match_count")


def write_team_competition_profiles(matches: pd.DataFrame, path: str | Path = "reports/team_competition_profiles.csv") -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    team_competition_profiles(matches).to_csv(target, index=False)

