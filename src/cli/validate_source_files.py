from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.data.fetching.source_fetcher import configured_sources, load_data_sources_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate that manual source files exist locally.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--data-sources-config", default="configs/data_sources.yaml")
    args = parser.parse_args()
    config = load_data_sources_config(args.data_sources_config)
    source = configured_sources(config).get(args.source)
    if not source:
        print(json.dumps({"source_name": args.source, "valid": False, "warnings": ["Unknown source."]}, indent=2))
        return
    raw_path = Path(source.get("raw_path") or source.get("raw_cache_path") or f"data/raw/{args.source}")
    files = [str(path) for path in raw_path.glob("**/*") if path.is_file()] if raw_path.exists() else []
    print(json.dumps({
        "source_name": args.source,
        "valid": bool(files) or not source.get("manual_download_required", False),
        "raw_path": str(raw_path),
        "file_count": len(files),
        "warnings": [] if files else ["No local source files found; dependent features will remain disabled."],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

