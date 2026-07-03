from __future__ import annotations

import argparse
import json

from src.cli.common import database_path, load_config
from src.data.fetching.source_fetcher import load_data_sources_config
from src.tracking.live_update_orchestrator import LiveUpdateOrchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a safe live-monitor cycle.")
    parser.add_argument("--competitions", default="top5")
    parser.add_argument("--today", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = load_config()
    result = LiveUpdateOrchestrator(config, load_data_sources_config(), database_path(config)).run_live_update_cycle(dry_run=args.dry_run)
    result["competitions"] = args.competitions
    result["today"] = args.today
    result["dry_run"] = args.dry_run
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

