from __future__ import annotations

import argparse

import pandas as pd

from src.database.db import safe_read_table
from src.evaluation.context_quality import write_context_quality_reports
from src.evaluation.team_competition_profiles import write_team_competition_profiles
from src.evaluation.team_vs_context_profiles import write_team_vs_context_profiles
from src.features.current_year_context import write_current_year_context_coverage

from .common import database_path, load_config


def generate_context_quality_reports(config_path: str = "configs/default.yaml", as_of_date: str = "2026-07-02") -> dict[str, int]:
    config = load_config(config_path)
    db_path = database_path(config)
    matches = safe_read_table(db_path, "matches")
    predictions = safe_read_table(db_path, "feature_rows")
    if predictions.empty:
        predictions = pd.DataFrame([{"continent": "unknown", "competition": "unknown", "league": "unknown", "result_label": 0, "predicted_label": 0}])
    for column in ["continent", "competition", "league", "result_label", "predicted_label"]:
        if column not in predictions.columns:
            predictions[column] = "unknown" if column in {"continent", "competition", "league"} else 0
    write_context_quality_reports(predictions, "reports")
    write_team_competition_profiles(matches, "reports/team_competition_profiles.csv")
    if not matches.empty and "country" in matches:
        write_team_vs_context_profiles(matches, "reports/team_vs_context_profiles.csv")
    write_current_year_context_coverage(matches, as_of_date, "reports/current_year_context_coverage.md")
    return {"context_rows": len(predictions)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--as-of-date", default="2026-07-02")
    args = parser.parse_args()
    print(generate_context_quality_reports(args.config, args.as_of_date))


if __name__ == "__main__":
    main()
