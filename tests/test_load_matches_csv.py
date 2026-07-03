from pathlib import Path
import pandas as pd
import yaml

from src.data_ingestion.load_matches_csv import load_matches
from src.database.db import read_table


def test_load_matches_csv_creates_matches_and_teams(tmp_path: Path) -> None:
    config_path = tmp_path / "config.yaml"
    raw_path = tmp_path / "matches.csv"
    db_path = tmp_path / "football_intelligence.sqlite3"

    pd.DataFrame([
        {
            "date": "2024-01-01",
            "home_team": "  Team   A ",
            "away_team": "Team B",
            "home_score": 2,
            "away_score": 1,
            "competition": "League X",
            "country": "Country Y",
            "neutral": 0,
            "home_manager": " Manager A ",
            "away_manager": "Manager B",
        }
    ]).to_csv(raw_path, index=False)

    yaml.safe_dump({
        "database_path": str(db_path),
        "raw_matches_path": str(raw_path),
    }, open(config_path, "w", encoding="utf-8"))

    assert load_matches(config_path) == 1
    assert load_matches(config_path) == 0

    teams = read_table(db_path, "teams")
    competitions = read_table(db_path, "competitions")
    matches = read_table(db_path, "matches")

    assert len(teams) == 2
    assert len(competitions) == 1
    assert len(matches) == 1
    assert set(teams["display_name"]) == {"Team A", "Team B"}
    assert "match_id" in matches.columns
    assert matches.iloc[0]["home_team"] == "Team A"
    assert matches.iloc[0]["home_score"] == 2
    assert matches.iloc[0]["away_score"] == 1
    assert matches.iloc[0]["home_manager"] == "Manager A"
    assert matches.iloc[0]["away_manager"] == "Manager B"


def test_sample_matches_csv_loads_successfully(tmp_path: Path) -> None:
    config_path = tmp_path / "config.yaml"
    db_path = tmp_path / "football_intelligence.sqlite3"
    sample_path = Path(__file__).resolve().parents[1] / "data" / "raw" / "sample_matches.csv"

    yaml.safe_dump({
        "database_path": str(db_path),
        "raw_matches_path": str(sample_path),
    }, open(config_path, "w", encoding="utf-8"))

    inserted = load_matches(config_path)
    matches = read_table(db_path, "matches")

    assert inserted >= 1
    assert len(matches) == inserted


def test_missing_required_columns_produce_clear_error(tmp_path: Path) -> None:
    config_path = tmp_path / "config.yaml"
    raw_path = tmp_path / "matches.csv"
    db_path = tmp_path / "football_intelligence.sqlite3"

    pd.DataFrame([{"date": "2024-01-01", "home_team": "Team A"}]).to_csv(raw_path, index=False)
    yaml.safe_dump({
        "database_path": str(db_path),
        "raw_matches_path": str(raw_path),
    }, open(config_path, "w", encoding="utf-8"))

    try:
        load_matches(config_path)
    except ValueError as exc:
        assert "Missing required columns" in str(exc)
    else:
        raise AssertionError("Missing required match columns should raise a clear error")
