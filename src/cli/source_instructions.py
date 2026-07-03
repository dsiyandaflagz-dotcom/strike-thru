from __future__ import annotations

import argparse
import json

from src.data.fetching.source_fetcher import configured_sources, load_data_sources_config
from src.data.fetching.source_instructions import manual_source_instructions


def main() -> None:
    parser = argparse.ArgumentParser(description="Show manual source setup instructions.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--data-sources-config", default="configs/data_sources.yaml")
    args = parser.parse_args()
    config = load_data_sources_config(args.data_sources_config)
    sources = configured_sources(config)
    if args.source not in sources:
        print(json.dumps({"source_name": args.source, "warnings": ["Unknown source."]}, indent=2))
        return
    print(json.dumps(manual_source_instructions(args.source, sources[args.source]), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

