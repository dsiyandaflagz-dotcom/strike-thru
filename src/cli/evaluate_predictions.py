from __future__ import annotations

import argparse

from src.database.db import safe_read_table

from .common import database_path, load_config


def evaluate_predictions(config_path: str = "configs/default.yaml") -> dict[str, int]:
    config = load_config(config_path)
    errors = safe_read_table(database_path(config), "walk_forward_error_history")
    return {"evaluation_rows": len(errors)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(evaluate_predictions(args.config))


if __name__ == "__main__":
    main()

