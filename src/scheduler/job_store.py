from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.database.db import write_dataframe
from src.database.schema import create_schema


def record_schedule_run(db_path: str | Path, rows: list[dict]) -> None:
    create_schema(db_path)
    if rows:
        write_dataframe(db_path, "source_fetch_schedule", pd.DataFrame(rows))

