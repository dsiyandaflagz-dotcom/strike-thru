from __future__ import annotations

import argparse

from src.database.db import list_tables, safe_read_table

from .common import database_path, load_config


def inspect_database(config_path: str = "configs/default.yaml") -> dict[str, int]:
    config = load_config(config_path)
    db_path = database_path(config)
    return {table: len(safe_read_table(db_path, table)) for table in list_tables(db_path)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(inspect_database(args.config))


if __name__ == "__main__":
    main()

