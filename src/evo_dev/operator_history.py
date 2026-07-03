from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from ..database.db import get_connection, safe_read_table
from ..database.schema import create_schema


@dataclass(frozen=True)
class OperatorEvent:
    run_id: str
    operator_name: str
    success: bool
    protected_hub_mutation_attempted: bool = False
    notes: str = ""
    created_at: str = ""

    def to_row(self) -> dict[str, object]:
        row = asdict(self)
        row["success"] = int(bool(self.success))
        row["protected_hub_mutation_attempted"] = int(bool(self.protected_hub_mutation_attempted))
        row["created_at"] = self.created_at or pd.Timestamp.utcnow().isoformat()
        return row


def record_operator_event(db_path: str | Path, event: OperatorEvent) -> None:
    create_schema(db_path)
    row = event.to_row()
    columns = ["run_id", "operator_name", "protected_hub_mutation_attempted", "success", "notes", "created_at"]
    with get_connection(db_path) as conn:
        conn.execute(
            f"INSERT INTO evo_dev_operator_history ({', '.join(columns)}) VALUES (?, ?, ?, ?, ?, ?)",
            tuple(row[column] for column in columns),
        )
        conn.commit()


def summarize_operator_history(db_path: str | Path) -> pd.DataFrame:
    create_schema(db_path)
    history = safe_read_table(db_path, "evo_dev_operator_history")
    if history.empty:
        return pd.DataFrame(columns=["operator_name", "attempts", "successes", "success_rate", "protected_hub_attempts"])
    grouped = history.groupby("operator_name", dropna=False)
    return pd.DataFrame([
        {
            "operator_name": str(name),
            "attempts": int(len(group)),
            "successes": int(pd.to_numeric(group["success"], errors="coerce").fillna(0).sum()),
            "success_rate": float(pd.to_numeric(group["success"], errors="coerce").fillna(0).mean()),
            "protected_hub_attempts": int(pd.to_numeric(group["protected_hub_mutation_attempted"], errors="coerce").fillna(0).sum()),
        }
        for name, group in grouped
    ])

