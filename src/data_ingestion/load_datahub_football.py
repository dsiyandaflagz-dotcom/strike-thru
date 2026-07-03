from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .source_registry import get_processed_target, get_source_metadata, validate_source_allowed
from .validate_source_files import drop_forbidden_columns


def load_datahub_football_csv(
    csv_path: str | Path,
    processed_path: str | Path | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    """Process a manually supplied DataHub football CSV with provenance metadata.

    DataHub datasets may derive from upstream result datasets, so downstream code
    must not treat duplicated rows as independent evidence.
    """
    source_name = "datahub_football"
    validate_source_allowed(source_name)
    df = pd.read_csv(csv_path)
    safe_df, dropped = drop_forbidden_columns(df, source_name)
    metadata = get_source_metadata(source_name)
    safe_df["source_name"] = metadata["source_name"]
    safe_df["source_trust_tier"] = metadata["trust_tier"]
    safe_df["source_provenance_note"] = metadata["provenance_note"]

    target = Path(processed_path) if processed_path else get_processed_target(source_name)
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_df.to_csv(target, index=False)
    return safe_df, dropped


def main() -> None:
    parser = argparse.ArgumentParser(description="Process a local DataHub football CSV safely")
    parser.add_argument("csv_path")
    parser.add_argument("--processed-path", default=None)
    args = parser.parse_args()
    _, dropped = load_datahub_football_csv(args.csv_path, args.processed_path)
    print(f"Processed DataHub football CSV. Dropped forbidden columns: {dropped}")


if __name__ == "__main__":
    main()

