from __future__ import annotations

import argparse

from src.learning.walk_forward_backtest import run_walk_forward_backtest

from .common import database_path, load_config


def walk_forward_train(config_path: str = "configs/default.yaml") -> dict[str, int]:
    config = load_config(config_path)
    predictions = run_walk_forward_backtest(database_path(config), config)
    return {"walk_forward_predictions": int(len(predictions))}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run chronological walk-forward training.")
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(walk_forward_train(args.config))


if __name__ == "__main__":
    main()
