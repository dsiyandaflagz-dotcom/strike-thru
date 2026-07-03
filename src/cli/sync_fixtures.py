from __future__ import annotations

import argparse
import json

from src.cli.common import database_path, load_config
from src.data.fetching.source_fetcher import load_data_sources_config
from src.tracking.fixture_sync import FixtureSyncService


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync fixtures through safe configured sources.")
    parser.add_argument("--competitions", default="top5")
    parser.add_argument("--days-ahead", type=int, default=14)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = load_config()
    rows = FixtureSyncService(config, load_data_sources_config(), database_path(config)).sync_upcoming_fixtures(args.days_ahead, dry_run=args.dry_run)
    print(json.dumps({"competitions": args.competitions, "fixtures_checked": len(rows), "dry_run": args.dry_run}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

