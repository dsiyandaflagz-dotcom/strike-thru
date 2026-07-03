from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import platform
from pathlib import Path
from typing import Any, Mapping

from src.database.db import get_connection
from src.database.schema import create_schema

from .candidate_lifecycle import express_candidate
from .system_genome import SystemGenome


@dataclass(frozen=True)
class CodeVersionMetadata:
    python_version: str
    platform: str
    package_version: str = "local"
    commit_hash: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return asdict(self)


@dataclass(frozen=True)
class ReproducibilityRecord:
    candidate_id: str
    candidate_config_hash: str
    random_seed: int
    config: dict[str, Any]
    code_version_metadata: dict[str, Any]
    parent_genome: dict[str, Any]
    candidate_genome: dict[str, Any]
    expression_trace: dict[str, Any]
    data_split_versions: dict[str, str]
    feature_schema_version: str
    model_version: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def code_version_metadata(commit_hash: str | None = None) -> CodeVersionMetadata:
    return CodeVersionMetadata(
        python_version=platform.python_version(),
        platform=platform.platform(),
        commit_hash=commit_hash,
    )


def stable_hash(payload: Mapping[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_reproducibility_record(
    *,
    candidate_id: str,
    parent_genome: SystemGenome | Mapping[str, Any],
    candidate_genome: SystemGenome | Mapping[str, Any],
    random_seed: int = 42,
    config: Mapping[str, Any] | None = None,
    data_split_versions: Mapping[str, str] | None = None,
    feature_schema_version: str = "feature_schema_v1",
    model_version: str = "mvp",
    commit_hash: str | None = None,
) -> ReproducibilityRecord:
    parent_payload = parent_genome.to_dict() if isinstance(parent_genome, SystemGenome) else dict(parent_genome)
    candidate_payload = candidate_genome.to_dict() if isinstance(candidate_genome, SystemGenome) else dict(candidate_genome)
    candidate_system = express_candidate(SystemGenome.from_dict(candidate_payload))
    expression_trace = {
        "genome_to_candidate_system": candidate_system,
        "expression_role": "trainable_prediction_system_recipe",
        "evo_dev_may_predict_matches_directly": False,
    }
    config_payload = dict(config or {})
    config_hash = stable_hash({
        "candidate_id": candidate_id,
        "random_seed": random_seed,
        "config": config_payload,
        "candidate_genome": candidate_payload,
        "expression_trace": expression_trace,
    })
    return ReproducibilityRecord(
        candidate_id=candidate_id,
        candidate_config_hash=config_hash,
        random_seed=random_seed,
        config=config_payload,
        code_version_metadata=code_version_metadata(commit_hash).to_dict(),
        parent_genome=parent_payload,
        candidate_genome=candidate_payload,
        expression_trace=expression_trace,
        data_split_versions=dict(data_split_versions or {
            "training": "training_set",
            "evolution_validation": "evolution_validation_set",
            "promotion_holdout": "promotion_holdout_set",
            "locked_final_test": "locked_final_test_set",
        }),
        feature_schema_version=feature_schema_version,
        model_version=model_version,
    )


def reconstruct_candidate(record: ReproducibilityRecord | Mapping[str, Any]) -> dict[str, Any]:
    payload = record.to_dict() if isinstance(record, ReproducibilityRecord) else dict(record)
    genome = SystemGenome.from_dict(dict(payload["candidate_genome"]))
    return {
        "candidate_id": payload["candidate_id"],
        "candidate_config_hash": payload["candidate_config_hash"],
        "random_seed": payload["random_seed"],
        "candidate_genome": genome.to_dict(),
        "candidate_system": express_candidate(genome),
        "feature_schema_version": payload["feature_schema_version"],
        "model_version": payload["model_version"],
    }


def write_reproducibility_record(path: str | Path, record: ReproducibilityRecord) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record.to_dict(), indent=2, sort_keys=True), encoding="utf-8")


def read_reproducibility_record(path: str | Path) -> ReproducibilityRecord:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return ReproducibilityRecord(**payload)


def save_reproducibility_record(db_path: str, record: ReproducibilityRecord) -> None:
    create_schema(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO evo_dev_reproducibility_records
                (candidate_id, candidate_config_hash, reproducibility_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                record.candidate_id,
                record.candidate_config_hash,
                json.dumps(record.to_dict(), sort_keys=True),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
