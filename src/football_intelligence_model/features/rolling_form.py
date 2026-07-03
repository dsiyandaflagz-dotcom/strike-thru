from __future__ import annotations

import pandas as pd


def add_rolling_form_features(matches: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """Create rolling home/away form features from prior results only."""
    df = matches.sort_values(["date", "home_team", "away_team"]).copy()
    df["home_result"] = (df["home_goals"] > df["away_goals"]).astype(int) - \
        (df["home_goals"] < df["away_goals"]).astype(int)
    df["away_result"] = (df["away_goals"] > df["home_goals"]).astype(int) - \
        (df["away_goals"] < df["home_goals"]).astype(int)

    df["home_form"] = 0.0
    df["away_form"] = 0.0

    histories: dict[str, list[int]] = {}
    for idx, row in df.iterrows():
        home_team = row["home_team"]
        away_team = row["away_team"]

        home_history = histories.get(home_team, [])
        away_history = histories.get(away_team, [])

        df.at[idx, "home_form"] = sum(
            home_history[-window:]) if home_history else 0.0
        df.at[idx, "away_form"] = sum(
            away_history[-window:]) if away_history else 0.0

        histories[home_team] = home_history + [int(row["home_result"])]
        histories[away_team] = away_history + [int(row["away_result"])]

    return df.reset_index(drop=True)
