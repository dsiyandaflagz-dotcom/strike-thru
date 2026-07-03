from __future__ import annotations

import argparse
import json

from src.cli.common import database_path, load_config
from src.data.fetching.source_fetcher import load_data_sources_config
from src.tracking.competition_tracker import CompetitionTracker
from src.tracking.fixture_sync import FixtureSyncService
from src.tracking.tracking_reports import generate_tracking_reports


def main() -> None:
    parser = argparse.ArgumentParser(description="Track top-five major European leagues safely.")
    parser.add_argument("--season", required=True)
    parser.add_argument("--as-of-date")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = load_config()
    data_sources = load_data_sources_config()
    db_path = database_path(config)
    tracker = CompetitionTracker(config, db_path)
    competitions = tracker.sync_tracked_competitions(args.season, args.as_of_date)
    fixtures = FixtureSyncService(config, data_sources, db_path).sync_upcoming_fixtures(14, dry_run=args.dry_run)
    reports = generate_tracking_reports(db_path, config.get("reports_dir", "reports"))
    print(json.dumps({"competitions_checked": len(competitions), "fixtures_checked": len(fixtures), "dry_run": args.dry_run, "reports": reports}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

