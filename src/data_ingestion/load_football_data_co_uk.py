from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .source_registry import get_processed_target, get_source_metadata, validate_source_allowed
from .validate_source_files import drop_forbidden_columns


SAFE_MATCH_STAT_COLUMNS = {
    "date",
    "time",
    "div",
    "hometeam",
    "awayteam",
    "fthg",
    "ftag",
    "ftr",
    "hthg",
    "htag",
    "htr",
    "hs",
    "as",
    "hst",
    "ast",
    "hf",
    "af",
    "hc",
    "ac",
    "hy",
    "ay",
    "hr",
    "ar",
}


def load_football_data_co_uk_csv(
    csv_path: str | Path,
    processed_path: str | Path | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    """Load a Football-Data.co.uk CSV and remove forbidden market columns.

    This loader does not scrape or fetch remote files. It expects a lawful local CSV
    and preserves raw files unchanged.
    """
    source_name = "football_data_co_uk"
    validate_source_allowed(source_name)
    df = pd.read_csv(csv_path)
    safe_df, dropped = drop_forbidden_columns(df, source_name)
    safe_df = safe_df.copy()
    metadata = get_source_metadata(source_name)
    safe_df["source_name"] = metadata["source_name"]
    safe_df["source_trust_tier"] = metadata["trust_tier"]
    safe_df["source_provenance_note"] = metadata["provenance_note"]

    target = Path(processed_path) if processed_path else get_processed_target(source_name)
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_df.to_csv(target, index=False)
    return safe_df, dropped


def main() -> None:
    parser = argparse.ArgumentParser(description="Process a local Football-Data.co.uk CSV safely")
    parser.add_argument("csv_path", help="Path to a local Football-Data.co.uk CSV")
    parser.add_argument("--processed-path", default=None, help="Optional processed CSV output path")
    args = parser.parse_args()
    _, dropped = load_football_data_co_uk_csv(args.csv_path, args.processed_path)
    print(f"Processed Football-Data.co.uk CSV. Dropped forbidden columns: {dropped}")


if __name__ == "__main__":
    main()

