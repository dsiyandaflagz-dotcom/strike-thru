from __future__ import annotations

import argparse

from src.data.feature_provenance import save_feature_provenance, write_feature_provenance_outputs

from .common import database_path, load_config


def generate_feature_provenance(config_path: str = "configs/default.yaml") -> dict[str, int]:
    config = load_config(config_path)
    count = save_feature_provenance(database_path(config))
    write_feature_provenance_outputs("reports")
    return {"feature_provenance_rows": count}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(generate_feature_provenance(args.config))


if __name__ == "__main__":
    main()

