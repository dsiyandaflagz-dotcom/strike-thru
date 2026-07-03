from pathlib import Path
import json
import subprocess
import sys

import pandas as pd
import yaml

from src.database.db import read_table
from src.database.schema import create_schema
from src.features.team_form import TEAM_FORM_COLUMNS
from src.models.predict_match import predict_match


REQUIRED_OUTPUT_KEYS = {
    "home_team",
    "away_team",
    "home_win_probability",
    "draw_probability",
    "away_win_probability",
    "expected_goals_home",
    "expected_goals_away",
    "most_likely_score",
    "upset_risk",
    "data_coverage_score",
    "key_reasons",
    "risk_factors",
    "missing_data_warnings",
    "monte_carlo_distribution",
    "model_version",
    "feature_schema_version",
}


def _write_config(tmp_path: Path, db_path: Path, models_dir: Path) -> Path:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        yaml.safe_dump({
            "database_path": str(db_path),
            "models_dir": str(models_dir),
            "random_seed": 42,
        }),
        encoding="utf-8",
    )
    return config_path


def _seed_prediction_state(db_path: Path) -> None:
    create_schema(db_path)
    current = pd.DataFrame([
        {"team": "Team A", "rating": 1600.0, "updated_at": "2024-01-01T00:00:00Z"},
        {"team": "Team B", "rating": 1450.0, "updated_at": "2024-01-01T00:00:00Z"},
    ])
    current.to_sql("current_team_elo", __import__("sqlite3").connect(db_path), if_exists="append", index=False)
    forms = pd.DataFrame([
        {
            "match_id": 1,
            "date": "2024-01-01",
            "team_id": 1,
            "team": "Team A",
            "opponent": "Team B",
            "is_home": 1,
            "neutral": 0,
            "last_5_points_per_game": 2.2,
            "last_10_points_per_game": 2.0,
            "last_5_goals_for": 2.0,
            "last_5_goals_against": 0.8,
            "last_10_goals_for": 1.8,
            "last_10_goals_against": 0.9,
            "clean_sheet_rate_last_5": 0.4,
            "clean_sheet_rate_last_10": 0.3,
            "failed_to_score_rate_last_5": 0.0,
            "failed_to_score_rate_last_10": 0.1,
            "home_form_points_per_game": 2.4,
            "away_form_points_per_game": 1.7,
            "neutral_form_points_per_game": 1.0,
            "recent_form_score": 0.6,
            "created_at": "2024-01-01T00:00:00Z",
        },
        {
            "match_id": 1,
            "date": "2024-01-01",
            "team_id": 2,
            "team": "Team B",
            "opponent": "Team A",
            "is_home": 0,
            "neutral": 0,
            "last_5_points_per_game": 0.8,
            "last_10_points_per_game": 1.0,
            "last_5_goals_for": 0.7,
            "last_5_goals_against": 1.6,
            "last_10_goals_for": 0.9,
            "last_10_goals_against": 1.5,
            "clean_sheet_rate_last_5": 0.1,
            "clean_sheet_rate_last_10": 0.1,
            "failed_to_score_rate_last_5": 0.4,
            "failed_to_score_rate_last_10": 0.3,
            "home_form_points_per_game": 1.1,
            "away_form_points_per_game": 0.6,
            "neutral_form_points_per_game": 1.0,
            "recent_form_score": -0.1,
            "created_at": "2024-01-01T00:00:00Z",
        },
    ], columns=TEAM_FORM_COLUMNS)
    forms.to_sql("rolling_form_features", __import__("sqlite3").connect(db_path), if_exists="append", index=False)


def test_predict_match_returns_required_json_shape_with_fallback(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    _seed_prediction_state(db_path)
    config_path = _write_config(tmp_path, db_path, models_dir)

    output = predict_match(
        "Team A",
        "Team B",
        0,
        config_path=config_path,
        simulate=True,
        n_simulations=200,
    )

    assert REQUIRED_OUTPUT_KEYS.issubset(output)
    total = output["home_win_probability"] + output["draw_probability"] + output["away_win_probability"]
    assert abs(total - 1.0) < 1e-8
    assert output["model_version"] == "elo_baseline_fallback+elo_goal_fallback"
    assert output["monte_carlo_distribution"]
    assert output["key_reasons"]
    assert all("odds" not in json.dumps(output).lower() for _ in [0])


def test_predict_match_cli_outputs_valid_json(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    _seed_prediction_state(db_path)
    config_path = _write_config(tmp_path, db_path, models_dir)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.models.predict_match",
            "--home",
            "Team A",
            "--away",
            "Team B",
            "--neutral",
            "0",
            "--simulate",
            "--n-simulations",
            "200",
            "--config",
            str(config_path),
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        capture_output=True,
        text=True,
    )
    output = json.loads(result.stdout)

    assert REQUIRED_OUTPUT_KEYS.issubset(output)
    assert output["home_team"] == "Team A"
    assert output["away_team"] == "Team B"
    assert output["monte_carlo_distribution"]


def test_predict_match_missing_data_warnings_for_unknown_teams(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    create_schema(db_path)
    config_path = _write_config(tmp_path, db_path, models_dir)

    output = predict_match("Unknown A", "Unknown B", 1, config_path=config_path)

    assert output["data_coverage_score"] < 1.0
    assert any("pre_match_elo_defaulted" in warning for warning in output["missing_data_warnings"])
    assert output["monte_carlo_distribution"] == {}
    assert output["risk_factors"]

