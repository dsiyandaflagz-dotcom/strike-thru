from __future__ import annotations

import argparse

from src.ratings.team_elo_engine import generate_team_elo_history, load_config
from src.ratings.elo_config import load_elo_config

from .common import database_path


def train_team_memory(config_path: str = "configs/default.yaml", from_date: str | None = None, to_date: str | None = None, as_of_date: str | None = None) -> dict[str, int | str | None]:
    config = load_config(config_path)
    history = generate_team_elo_history(database_path(config), load_elo_config(config.get("elo", {})))
    if from_date:
        history = history[history["date"] >= from_date]
    if to_date:
        history = history[history["date"] <= to_date]
    if as_of_date:
        history = history[history["date"] <= as_of_date]
    return {"team_memory_rows": int(len(history)), "as_of_date": as_of_date}


def main() -> None:
    parser = argparse.ArgumentParser(description="Train chronological team memory.")
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--from-date", default=None)
    parser.add_argument("--to-date", default=None)
    parser.add_argument("--as-of-date", default=None)
    args = parser.parse_args()
    print(train_team_memory(args.config, args.from_date, args.to_date, args.as_of_date))


if __name__ == "__main__":
    main()

