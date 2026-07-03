from __future__ import annotations

from pathlib import Path
import re
import sqlite3

import pandas as pd


_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_identifier(identifier: str) -> None:
    if not _IDENTIFIER_PATTERN.match(identifier):
        raise ValueError(f"Unsafe SQL identifier: {identifier!r}")


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def execute_sql(db_path: str | Path, sql: str, params: tuple | None = None) -> None:
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params or ())
        conn.commit()


def read_table(db_path: str | Path, table_name: str) -> pd.DataFrame:
    _validate_identifier(table_name)
    with get_connection(db_path) as conn:
        return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)


def write_dataframe(
    db_path: str | Path,
    table_name: str,
    df: pd.DataFrame,
    if_exists: str = "append",
) -> None:
    _validate_identifier(table_name)
    if if_exists not in {"fail", "replace", "append"}:
        raise ValueError("if_exists must be one of: fail, replace, append")
    with get_connection(db_path) as conn:
        df.to_sql(table_name, conn, if_exists=if_exists, index=False)


def upsert_dataframe(
    db_path: str | Path,
    table_name: str,
    df: pd.DataFrame,
    key_columns: list[str],
) -> None:
    _validate_identifier(table_name)
    for column in key_columns:
        _validate_identifier(column)
    if df.empty:
        return
    missing = [column for column in key_columns if column not in df.columns]
    if missing:
        raise ValueError(f"Missing key columns for upsert: {missing}")

    columns = list(df.columns)
    for column in columns:
        _validate_identifier(column)
    placeholders = ", ".join(["?"] * len(columns))
    column_sql = ", ".join(columns)
    conflict_sql = ", ".join(key_columns)
    update_columns = [column for column in columns if column not in key_columns]
    if update_columns:
        update_sql = ", ".join([f"{column} = excluded.{column}" for column in update_columns])
        sql = (
            f"INSERT INTO {table_name} ({column_sql}) VALUES ({placeholders}) "
            f"ON CONFLICT({conflict_sql}) DO UPDATE SET {update_sql}"
        )
    else:
        sql = (
            f"INSERT INTO {table_name} ({column_sql}) VALUES ({placeholders}) "
            f"ON CONFLICT({conflict_sql}) DO NOTHING"
        )
    values = [tuple(row[column] for column in columns) for _, row in df.iterrows()]
    with get_connection(db_path) as conn:
        conn.executemany(sql, values)
        conn.commit()


def table_exists(db_path: str | Path, table_name: str) -> bool:
    _validate_identifier(table_name)
    query = "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?"
    with get_connection(db_path) as conn:
        return conn.execute(query, (table_name,)).fetchone() is not None


def list_tables(db_path: str | Path) -> list[str]:
    query = "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    with get_connection(db_path) as conn:
        rows = conn.execute(query).fetchall()
    return [row[0] for row in rows]


def safe_read_table(db_path: str | Path, table_name: str) -> pd.DataFrame:
    if not table_exists(db_path, table_name):
        return pd.DataFrame()
    return read_table(db_path, table_name)
