from __future__ import annotations

import argparse
import json

from src.cli.common import database_path, load_config
from src.tracking.post_match_update import PostMatchUpdateService
from src.tracking.pre_match_update import PreMatchUpdateService


def main() -> None:
    parser = argparse.ArgumentParser(description="Update a tracked match lifecycle.")
    parser.add_argument("--match-id", required=True, type=int)
    parser.add_argument("--mode", choices=["pre_match", "live", "post_match", "auto"], default="auto")
    args = parser.parse_args()
    config = load_config()
    db_path = database_path(config)
    if args.mode in {"pre_match", "auto"}:
        result = PreMatchUpdateService(config, db_path).generate_pre_match_prediction_if_ready(args.match_id)
    elif args.mode == "post_match":
        result = PostMatchUpdateService(config, db_path).confirm_final_result(args.match_id)
    else:
        result = {"match_id": args.match_id, "mode": "live", "warnings": ["Use src.cli.live_monitor for live cycle updates."]}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

