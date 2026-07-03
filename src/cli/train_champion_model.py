from __future__ import annotations

import argparse

from src.learning.retrain_pipeline import run_retrain_pipeline

from .common import database_path, load_config


def train_champion_model(config_path: str = "configs/default.yaml") -> dict[str, object]:
    config = load_config(config_path)
    return run_retrain_pipeline(database_path(config), {
        "accuracy": 0.0,
        "log_loss": 0.70,
        "brier_score": 0.22,
        "calibration_error": 0.05,
        "draw_quality": 0.40,
        "data_coverage": 0.70,
        "missing_data_robustness": 0.75,
        "no_leakage": True,
        "complexity_penalty": 0.02,
        "max_complexity_penalty": 1.0,
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/default.yaml")
    args = parser.parse_args()
    print(train_champion_model(args.config))


if __name__ == "__main__":
    main()

