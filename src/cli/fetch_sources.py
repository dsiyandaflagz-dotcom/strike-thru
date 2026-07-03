from __future__ import annotations

import argparse
import json

from src.cli.common import load_config
from src.data.fetching.fetch_report import write_fetch_reports
from src.data.fetching.source_fetcher import fetch_all_sources, fetch_source, load_data_sources_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Safely fetch configured free data sources.")
    parser.add_argument("--all", action="store_true", help="Fetch all configured sources.")
    parser.add_argument("--source", help="Fetch a single source.")
    parser.add_argument("--from-date")
    parser.add_argument("--to-date")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--offline-cache-only", action="store_true")
    parser.add_argument("--data-sources-config", default="configs/data_sources.yaml")
    parser.add_argument("--default-config", default="configs/default.yaml")
    args = parser.parse_args()

    data_sources = load_data_sources_config(args.data_sources_config)
    default_config = load_config(args.default_config)
    data_sources["database_path"] = default_config.get("database_path", "data/processed/football_intelligence.sqlite3")
    if args.all or not args.source:
        results = fetch_all_sources(data_sources, dry_run=args.dry_run, offline_cache_only=args.offline_cache_only)
    else:
        results = [fetch_source(args.source, data_sources, dry_run=args.dry_run, offline_cache_only=args.offline_cache_only, from_date=args.from_date, to_date=args.to_date)]
    reports = write_fetch_reports(results, reports_dir=default_config.get("reports_dir", "reports"))
    print(json.dumps({"results": [result.to_dict() for result in results], "reports": reports}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

