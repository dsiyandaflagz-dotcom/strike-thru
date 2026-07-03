from __future__ import annotations

from pathlib import Path
import sqlite3
import pandas as pd


def ensure_database(db_path: str | Path) -> str:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.touch()
    return str(path)


def write_matches_to_sqlite(df: pd.DataFrame, db_path: str | Path, table_name: str = "matches") -> None:
    db_path = ensure_database(db_path)
    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        conn.commit()
    finally:
        conn.close()
