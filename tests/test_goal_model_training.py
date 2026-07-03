import json
from pathlib import Path

import pandas as pd

from src.features.build_feature_table import MODEL_FEATURE_COLUMNS
from src.models.train_goal_model import run_training, train_goal_models


def _feature_rows() -> pd.DataFrame:
    rows = []
    for idx in range(1, 7):
        row = {column: float(idx) for column in MODEL_FEATURE_COLUMNS}
        row.update({
            "match_id": idx,
            "date": f"2024-02-{idx:02d}",
            "home_team": f"Home {idx}",
            "away_team": f"Away {idx}",
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "result_label": idx % 3,
            "home_win": 0,
            "draw": 0,
            "away_win": 0,
            "home_score": idx % 4,
            "away_score": (idx + 1) % 3,
            "created_at": "2024-01-01T00:00:00Z",
        })
        rows.append(row)
    return pd.DataFrame(rows)


def test_goal_models_train_and_evaluate() -> None:
    result = train_goal_models(_feature_rows())

    assert result["home_model"] is not None
    assert result["away_model"] is not None
    assert result["feature_columns"] == MODEL_FEATURE_COLUMNS
    assert "home_goal_model" in result["evaluation"]
    assert "away_goal_model" in result["evaluation"]


def test_goal_model_cli_outputs_are_saved(tmp_path: Path) -> None:
    db_path = tmp_path / "football.sqlite3"
    models_dir = tmp_path / "models"
    reports_dir = tmp_path / "reports"
    config_path = tmp_path / "config.yaml"
    _feature_rows().to_sql("feature_rows", __import__("sqlite3").connect(db_path), index=False)
    config_path.write_text(
        f"database_path: {db_path}\nmodels_dir: {models_dir}\nreports_dir: {reports_dir}\nrandom_seed: 42\n",
        encoding="utf-8",
    )

    run_training(config_path)

    assert (models_dir / "home_goal_model.joblib").exists()
    assert (models_dir / "away_goal_model.joblib").exists()
    assert (models_dir / "goal_model_features.json").exists()
    report = json.loads((reports_dir / "goal_model_evaluation.json").read_text(encoding="utf-8"))
    assert report["split"] == "date_based"
