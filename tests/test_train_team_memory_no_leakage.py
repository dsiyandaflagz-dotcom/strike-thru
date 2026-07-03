import pandas as pd

from src.cli.load_matches import load_matches_from_path
from src.cli.train_team_memory import train_team_memory
from src.database.db import read_table


def test_train_team_memory_updates_after_result_revealed(tmp_path) -> None:
    db_path = tmp_path / "football.sqlite3"
    csv_path = tmp_path / "matches.csv"
    config = tmp_path / "config.yaml"
    config.write_text(f"database_path: {db_path.as_posix()}\n", encoding="utf-8")
    pd.DataFrame([
        {"date": "2024-01-01", "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0, "competition": "L", "season": "2024", "country": "X", "neutral": 0},
    ]).to_csv(csv_path, index=False)
    load_matches_from_path(csv_path, db_path)

    result = train_team_memory(str(config))
    history = read_table(db_path, "team_elo_history")

    assert result["team_memory_rows"] == 2
    assert set(history["pre_match_elo"]) == {1500.0}
    assert any(history["post_match_elo"] != history["pre_match_elo"])

