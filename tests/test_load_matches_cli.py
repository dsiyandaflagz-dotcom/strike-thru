import pandas as pd

from src.cli.load_matches import load_matches_from_path
from src.database.db import read_table


def test_load_matches_cli_loads_csv_and_handles_duplicates(tmp_path) -> None:
    csv_path = tmp_path / "matches.csv"
    db_path = tmp_path / "football.sqlite3"
    pd.DataFrame([
        {"date": "2024-01-01", "home_team": "Team A", "away_team": "Team B", "home_goals": 2, "away_goals": 1, "competition": "League", "season": "2024", "country": "X", "neutral": 0},
        {"date": "2024-01-01", "home_team": "Team A", "away_team": "Team B", "home_goals": 2, "away_goals": 1, "competition": "League", "season": "2024", "country": "X", "neutral": 0},
    ]).to_csv(csv_path, index=False)

    inserted = load_matches_from_path(csv_path, db_path)
    matches = read_table(db_path, "matches")

    assert inserted == 1
    assert len(matches) == 1


def test_load_matches_cli_rejects_betting_fields(tmp_path) -> None:
    csv_path = tmp_path / "matches.csv"
    pd.DataFrame([{"date": "2024-01-01", "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 1, "competition": "L", "season": "2024", "home_odds": 2.0}]).to_csv(csv_path, index=False)
    try:
        load_matches_from_path(csv_path, tmp_path / "football.sqlite3")
    except ValueError as exc:
        assert "Forbidden columns" in str(exc)
    else:
        raise AssertionError("Betting fields should be rejected")

