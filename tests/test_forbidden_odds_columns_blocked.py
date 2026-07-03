from pathlib import Path

import pandas as pd

from src.data_ingestion.load_football_data_co_uk import load_football_data_co_uk_csv
from src.data_ingestion.validate_source_files import find_forbidden_columns, raise_if_forbidden_columns


def test_football_data_co_uk_loader_drops_forbidden_columns(tmp_path: Path) -> None:
    raw_path = tmp_path / "fd.csv"
    processed_path = tmp_path / "processed.csv"
    pd.DataFrame([
        {
            "Date": "2024-01-01",
            "HomeTeam": "Team A",
            "AwayTeam": "Team B",
            "FTHG": 2,
            "FTAG": 1,
            "B365H": 1.5,
            "BbAvA": 6.0,
            "ProviderPrediction": "home",
        }
    ]).to_csv(raw_path, index=False)

    processed, dropped = load_football_data_co_uk_csv(raw_path, processed_path)

    assert {"B365H", "BbAvA", "ProviderPrediction"}.issubset(set(dropped))
    assert "B365H" not in processed.columns
    assert "BbAvA" not in processed.columns
    assert "ProviderPrediction" not in processed.columns
    assert processed_path.exists()


def test_local_source_rejects_forbidden_columns() -> None:
    df = pd.DataFrame([{"home_team": "A", "away_team": "B", "home_odds": 2.0}])
    forbidden = find_forbidden_columns(df.columns, "local_csv")
    assert "home_odds" in forbidden
    try:
        raise_if_forbidden_columns(df, "local_csv")
    except ValueError as exc:
        assert "Forbidden columns" in str(exc)
    else:
        raise AssertionError("Forbidden local fields should be rejected")

