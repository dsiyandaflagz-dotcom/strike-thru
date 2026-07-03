from pathlib import Path

from src.learning.model_registry import (
    ModelRegistryRecord,
    get_champion,
    list_registered_models,
    promote_to_champion,
    register_model,
)


def _record(version: str, status: str = "challenger", log_loss: float = 0.7) -> ModelRegistryRecord:
    return ModelRegistryRecord(
        model_name="result_model",
        model_version=version,
        genome_version=None,
        model_type="classifier",
        artifact_path=f"models/{version}.joblib",
        feature_schema_path="models/result_model_features.json",
        training_start="2020-01-01",
        training_end="2022-12-31",
        validation_start="2023-01-01",
        validation_end="2023-12-31",
        walk_forward_backtest_id="wf_001",
        accuracy=0.5,
        log_loss=log_loss,
        brier_score=0.2,
        calibration_error=0.05,
        draw_quality=0.4,
        data_coverage=0.9,
        status=status,
        promoted_to_champion=status == "champion",
    )


def test_model_registry_tracks_champion_and_challenger(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"

    register_model(db_path, _record("v1", "champion", 0.70))
    register_model(db_path, _record("v2", "challenger", 0.65))
    promote_to_champion(db_path, "v2")

    champion = get_champion(db_path)
    models = list_registered_models(db_path)

    assert champion is not None
    assert champion["model_version"] == "v2"
    assert int(champion["promoted_to_champion"]) == 1
    old = models[models["model_version"] == "v1"].iloc[0]
    assert old["status"] == "archived"


def test_model_registry_replaces_duplicate_versions(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"

    register_model(db_path, _record("v1", "challenger", 0.70))
    register_model(db_path, _record("v1", "challenger", 0.60))
    models = list_registered_models(db_path)

    assert len(models) == 1
    assert float(models.iloc[0]["log_loss"]) == 0.60

