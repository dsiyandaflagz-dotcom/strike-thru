from __future__ import annotations

from pathlib import Path
import re

import pandas as pd

from .source_registry import FORBIDDEN_DATA_FIELDS, validate_source_allowed


def normalize_field_name(field_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(field_name).strip().lower()).strip("_")


def find_forbidden_columns(columns: list[str] | pd.Index, source_name: str = "local_csv") -> list[str]:
    metadata = validate_source_allowed(source_name)
    forbidden_tokens = set(metadata.forbidden_fields) | FORBIDDEN_DATA_FIELDS
    forbidden = []
    for column in columns:
        normalized = normalize_field_name(str(column))
        compact = normalized.replace("_", "")
        for token in forbidden_tokens:
            token_norm = normalize_field_name(token)
            token_compact = token_norm.replace("_", "")
            if token_norm and (token_norm in normalized or token_compact in compact):
                forbidden.append(str(column))
                break
    return sorted(set(forbidden))


def raise_if_forbidden_columns(df: pd.DataFrame, source_name: str = "local_csv") -> None:
    forbidden = find_forbidden_columns(df.columns, source_name)
    if forbidden:
        raise ValueError(
            f"Forbidden columns detected for {source_name}: {forbidden}. "
            "Odds, bookmaker, market, and provider prediction fields are blocked."
        )


def drop_forbidden_columns(df: pd.DataFrame, source_name: str) -> tuple[pd.DataFrame, list[str]]:
    forbidden = find_forbidden_columns(df.columns, source_name)
    if not forbidden:
        return df.copy(), []
    return df.drop(columns=forbidden).copy(), forbidden


def validate_csv_file(
    csv_path: str | Path,
    source_name: str,
    *,
    drop_forbidden: bool = False,
) -> tuple[pd.DataFrame, list[str]]:
    validate_source_allowed(source_name)
    df = pd.read_csv(csv_path)
    if drop_forbidden:
        return drop_forbidden_columns(df, source_name)
    raise_if_forbidden_columns(df, source_name)
    return df, []

