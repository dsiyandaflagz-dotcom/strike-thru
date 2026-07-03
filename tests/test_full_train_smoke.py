import pandas as pd

from src.cli.full_train import full_train


def test_full_train_smoke_runs_pipeline(tmp_path) -> None:
    db_path = tmp_path / "football.sqlite3"
    csv_path = tmp_path / "matches.csv"
    config = tmp_path / "config.yaml"
    config.write_text(f"database_path: {db_path.as_posix()}\nreports_dir: {tmp_path.as_posix()}\n", encoding="utf-8")
    pd.DataFrame([
        {"date": "2024-01-01", "home_team": "A", "away_team": "B", "home_goals": 1, "away_goals": 0, "competition": "L", "season": "2024", "country": "X", "neutral": 0},
    ]).to_csv(csv_path, index=False)

    result = full_train(data=str(csv_path), config_path=str(config), as_of_date="2024-01-02")

    assert result["load_data"] == 1
    assert result["dashboard_ready_exports"] is True

