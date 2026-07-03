from __future__ import annotations

import argparse

from src.data.source_registry import seed_source_registry, write_registry_report
from src.data.source_coverage_audit import audit_configured_sources, save_coverage_records, write_coverage_outputs

from .common import database_path, load_config


def audit_sources(config_path: str = "configs/default.yaml") -> dict[str, int]:
    config = load_config(config_path)
    db_path = database_path(config)
    source_count = seed_source_registry(db_path)
    records = audit_configured_sources()
    save_coverage_records(db_path, records)
    write_registry_report("reports/full_data_source_registry.md")
    write_coverage_outputs(records, "reports")
    return {"sources": source_count, "coverage_rows": len(records)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(audit_sources(args.config))


if __name__ == "__main__":
    main()

