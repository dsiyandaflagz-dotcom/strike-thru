import json
from pathlib import Path

import pandas as pd

from src.models.train_result_model import train_result_model, run_training
from src.features.build_feature_table import MODEL_FEATURE_COLUMNS


def _feature_rows() -> pd.DataFrame:
    rows = []
    labels = [2, 1, 0, 2, 1, 0]
    for idx, label in enumerate(labels, start=1):
        row = {column: float(idx) for column in MODEL_FEATURE_COLUMNS}
        row.update({
            "match_id": idx,
            "date": f"2024-01-{idx:02d}",
            "home_team": f"Home {idx}",
            "away_team": f"Away {idx}",
            "competition": "league",
            "country": "Country Y",
            "neutral": 0,
            "result_label": label,
            "home_win": int(label == 2),
            "draw": int(label == 1),
            "away_win": int(label == 0),
            "home_score": 2 if label == 2 else 1,
            "away_score": 2 if label == 0 else 1,
            "created_at": "2024-01-01T00:00:00Z",
        })
        rows.append(row)
    return pd.DataFrame(rows)


def test_result_model_trains_and_evaluates() -> None:
    result = train_result_model(_feature_rows())

    assert result["model"] is not None
    assert result["feature_columns"] == MODEL_FEATURE_COLUMNS
    assert "accuracy" in result["evaluation"]
    assert "log_loss" in result["evaluation"]
    assert "brier_score" in result["evaluation"]


def test_result_model_cli_outputs_are_saved(tmp_path: Path) -> None:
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

    assert (models_dir / "result_model.joblib").exists()
    assert (models_dir / "result_model_features.json").exists()
    assert (reports_dir / "result_model_evaluation.json").exists()
    report = json.loads((reports_dir / "result_model_evaluation.json").read_text(encoding="utf-8"))
    assert report["split"] == "date_based"
