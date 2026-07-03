from __future__ import annotations

import argparse
import json

from src.cli.common import database_path, load_config
from src.data.fetching.source_fetcher import load_data_sources_config
from src.scheduler.scheduler import Scheduler


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one safe scheduler cycle.")
    parser.add_argument("--competitions", default="top5")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--offline-cache-only", action="store_true")
    args = parser.parse_args()
    config = load_config()
    result = Scheduler(config, load_data_sources_config(), database_path(config)).run_once(dry_run=args.dry_run, offline_cache_only=args.offline_cache_only)
    result["competitions"] = args.competitions
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

