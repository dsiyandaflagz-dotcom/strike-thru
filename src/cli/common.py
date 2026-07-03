from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_config(config_path: str | Path = "configs/default.yaml") -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", "data/processed/football_intelligence.sqlite3"))


def date_in_range(value: str, from_date: str | None, to_date: str | None) -> bool:
    if from_date and value < from_date:
        return False
    if to_date and value > to_date:
        return False
    return True

