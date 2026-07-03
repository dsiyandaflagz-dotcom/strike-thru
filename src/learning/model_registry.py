from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from ..database.db import get_connection, read_table, safe_read_table
from ..database.schema import create_schema


REGISTRY_COLUMNS = [
    "model_name",
    "model_version",
    "genome_version",
    "model_type",
    "artifact_path",
    "feature_schema_path",
    "training_start",
    "training_end",
    "validation_start",
    "validation_end",
    "walk_forward_backtest_id",
    "accuracy",
    "log_loss",
    "brier_score",
    "calibration_error",
    "draw_quality",
    "data_coverage",
    "promoted_to_champion",
    "status",
    "created_at",
]


@dataclass(frozen=True)
class ModelRegistryRecord:
    model_name: str
    model_version: str
    model_type: str
    artifact_path: str
    feature_schema_path: str
    training_start: str
    training_end: str
    validation_start: str
    validation_end: str
    walk_forward_backtest_id: str
    accuracy: float
    log_loss: float
    brier_score: float
    calibration_error: float
    draw_quality: float
    data_coverage: float
    genome_version: str | None = None
    promoted_to_champion: bool = False
    status: str = "challenger"
    created_at: str = ""

    def to_row(self) -> dict[str, object]:
        row = asdict(self)
        row["promoted_to_champion"] = int(bool(self.promoted_to_champion))
        row["created_at"] = self.created_at or pd.Timestamp.utcnow().isoformat()
        return row


def register_model(db_path: str | Path, record: ModelRegistryRecord) -> None:
    create_schema(db_path)
    row = record.to_row()
    values = [row.get(column) for column in REGISTRY_COLUMNS]
    placeholders = ", ".join(["?"] * len(REGISTRY_COLUMNS))
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM model_registry WHERE model_version = ?", (record.model_version,))
        conn.execute(
            f"INSERT INTO model_registry ({', '.join(REGISTRY_COLUMNS)}) VALUES ({placeholders})",
            values,
        )
        conn.commit()


def list_registered_models(db_path: str | Path) -> pd.DataFrame:
    create_schema(db_path)
    return safe_read_table(db_path, "model_registry")


def get_model_by_version(db_path: str | Path, model_version: str) -> dict[str, object] | None:
    models = list_registered_models(db_path)
    if models.empty:
        return None
    rows = models[models["model_version"] == model_version]
    if rows.empty:
        return None
    return rows.iloc[-1].to_dict()


def get_champion(db_path: str | Path) -> dict[str, object] | None:
    models = list_registered_models(db_path)
    if models.empty:
        return None
    rows = models[models["status"] == "champion"]
    if rows.empty:
        return None
    return rows.sort_values("created_at").iloc[-1].to_dict()


def promote_to_champion(db_path: str | Path, model_version: str) -> None:
    create_schema(db_path)
    if get_model_by_version(db_path, model_version) is None:
        raise ValueError(f"Unknown model version: {model_version}")
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE model_registry SET status = 'archived', promoted_to_champion = 0 WHERE status = 'champion'"
        )
        conn.execute(
            """
            UPDATE model_registry
            SET status = 'champion', promoted_to_champion = 1
            WHERE model_version = ?
            """,
            (model_version,),
        )
        conn.commit()


def register_challenger(db_path: str | Path, record: ModelRegistryRecord) -> None:
    register_model(db_path, ModelRegistryRecord(**{**asdict(record), "status": "challenger", "promoted_to_champion": False}))


def registry_metrics(record: dict[str, object] | pd.Series) -> dict[str, float]:
    getter = record.get if hasattr(record, "get") else lambda key, default=None: default
    return {
        "accuracy": float(getter("accuracy", 0.0) or 0.0),
        "log_loss": float(getter("log_loss", float("inf")) or float("inf")),
        "brier_score": float(getter("brier_score", float("inf")) or float("inf")),
        "calibration_error": float(getter("calibration_error", float("inf")) or float("inf")),
        "draw_quality": float(getter("draw_quality", 0.0) or 0.0),
        "data_coverage": float(getter("data_coverage", 0.0) or 0.0),
    }

