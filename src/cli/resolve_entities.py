from __future__ import annotations

import argparse

from src.database.db import safe_read_table
from src.entity_resolution.team_mapper import TeamMapper

from .common import database_path, load_config


def resolve_entities(config_path: str = "configs/default.yaml") -> dict[str, int]:
    config = load_config(config_path)
    matches = safe_read_table(database_path(config), "matches")
    mapper = TeamMapper()
    for _, row in matches.iterrows():
        mapper.map(str(row["home_team"]))
        mapper.map(str(row["away_team"]))
    return {"team_audit_records": len(mapper.get_audit_trail())}


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolve team/player entities safely.")
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(resolve_entities(args.config))


if __name__ == "__main__":
    main()

