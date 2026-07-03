from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .source_registry import get_processed_target, get_source_metadata, validate_source_allowed
from .validate_source_files import drop_forbidden_columns


def load_engsoccerdata_csv(
    csv_path: str | Path,
    processed_path: str | Path | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    """Process a manually supplied engsoccerdata export for historical results.

    This is intended for deep historical result baselines and long-term Elo state.
    It does not fetch remote data and does not invent coverage.
    """
    source_name = "engsoccerdata"
    validate_source_allowed(source_name)
    df = pd.read_csv(csv_path)
    safe_df, dropped = drop_forbidden_columns(df, source_name)
    metadata = get_source_metadata(source_name)
    safe_df["source_name"] = metadata["source_name"]
    safe_df["source_trust_tier"] = metadata["trust_tier"]
    safe_df["source_provenance_note"] = metadata["provenance_note"]
    safe_df["source_licence_note"] = metadata["licence_note"]

    target = Path(processed_path) if processed_path else get_processed_target(source_name)
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_df.to_csv(target, index=False)
    return safe_df, dropped


def main() -> None:
    parser = argparse.ArgumentParser(description="Process a local engsoccerdata CSV safely")
    parser.add_argument("csv_path")
    parser.add_argument("--processed-path", default=None)
    args = parser.parse_args()
    _, dropped = load_engsoccerdata_csv(args.csv_path, args.processed_path)
    print(f"Processed engsoccerdata CSV. Dropped forbidden columns: {dropped}")


if __name__ == "__main__":
    main()

