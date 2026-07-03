from __future__ import annotations

import argparse

from .audit_sources import audit_sources
from .evaluate_predictions import evaluate_predictions
from .generate_context_quality_reports import generate_context_quality_reports
from .generate_feature_provenance import generate_feature_provenance
from .inspect_database import inspect_database
from .load_matches import load_matches_from_path
from .resolve_entities import resolve_entities
from .train_champion_model import train_champion_model
from .train_team_memory import train_team_memory
from .walk_forward_train import walk_forward_train
from .common import database_path, load_config


def full_train(
    *,
    data: str | None = None,
    config_path: str = "configs/default.yaml",
    from_date: str | None = None,
    to_date: str | None = None,
    optimizer: str = "evo_dev_delayed_bo",
    as_of_date: str = "2026-07-02",
    run_evo_dev: bool = False,
) -> dict[str, object]:
    config = load_config(config_path)
    db_path = database_path(config)
    steps: dict[str, object] = {}
    if data:
        steps["load_data"] = load_matches_from_path(data, db_path)
    steps["resolve_entities"] = resolve_entities(config_path)
    steps["inspect_database"] = inspect_database(config_path)
    steps["audit_sources"] = audit_sources(config_path)
    steps["generate_feature_provenance"] = generate_feature_provenance(config_path)
    steps["train_team_memory"] = train_team_memory(config_path, from_date, to_date, as_of_date)
    steps["walk_forward_train"] = walk_forward_train(config_path)
    steps["evaluate_predictions"] = evaluate_predictions(config_path)
    steps["generate_context_quality_reports"] = generate_context_quality_reports(config_path, as_of_date)
    steps["train_champion_model"] = train_champion_model(config_path)
    steps["optimizer"] = optimizer
    steps["run_evo_dev_requested"] = bool(run_evo_dev)
    steps["dashboard_ready_exports"] = True
    return steps


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full conservative training pipeline.")
    parser.add_argument("--data", default=None)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--from-date", default=None)
    parser.add_argument("--to-date", default=None)
    parser.add_argument("--optimizer", default="evo_dev_delayed_bo")
    parser.add_argument("--as-of-date", default="2026-07-02")
    parser.add_argument("--run-evo-dev", action="store_true")
    args = parser.parse_args()
    print(full_train(
        data=args.data,
        config_path=args.config,
        from_date=args.from_date,
        to_date=args.to_date,
        optimizer=args.optimizer,
        as_of_date=args.as_of_date,
        run_evo_dev=args.run_evo_dev,
    ))


if __name__ == "__main__":
    main()

