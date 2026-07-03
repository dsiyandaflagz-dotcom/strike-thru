from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from src.database.db import get_connection, safe_read_table
from src.database.schema import create_schema
from src.entity_resolution.player_mapper import make_player_key

from .ingestion_common import json_dumps, utc_now, write_csv_report


@dataclass(frozen=True)
class ProviderPlayerMappingResult:
    provider_name: str
    provider_player_id: str | None
    canonical_player_id: str | None
    player_name: str | None
    team: str | None
    confidence_label: str
    ambiguous: bool
    warning: str

    @property
    def resolved(self) -> bool:
        return self.canonical_player_id is not None and not self.ambiguous

    @property
    def matched(self) -> bool:
        return self.resolved

    @property
    def display_name(self) -> str | None:
        return self.player_name

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ProviderBackedPlayerMapper:
    """Provider-first player mapper that never silently merges ambiguity."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else None
        if self.db_path is not None:
            create_schema(self.db_path)

    def resolve(
        self,
        *,
        provider_name: str,
        provider_player_id: str | int | None = None,
        player_name: str | None = None,
        team: str | None = None,
        date_of_birth: str | None = None,
    ) -> ProviderPlayerMappingResult:
        provider_id = None if provider_player_id is None else str(provider_player_id)
        if provider_id:
            existing = self._lookup_provider_id(provider_name, provider_id)
            if existing:
                return ProviderPlayerMappingResult(provider_name, provider_id, existing["canonical_player_id"], player_name or existing.get("player_name"), team, "exact_provider_id", False, "")
            canonical_id = f"{provider_name}:{provider_id}"
            self._store_provider_mapping(provider_name, provider_id, canonical_id, player_name, team, "exact_provider_id")
            return ProviderPlayerMappingResult(provider_name, provider_id, canonical_id, player_name, team, "exact_provider_id", False, "")

        candidates = self._name_candidates(player_name, team)
        if len(candidates) == 1:
            canonical_id = str(candidates[0]["canonical_player_id"])
            return ProviderPlayerMappingResult(provider_name, None, canonical_id, player_name, team, "name_team_fallback", False, "")
        if len(candidates) > 1:
            result = ProviderPlayerMappingResult(provider_name, None, None, player_name, team, "ambiguous", True, "Ambiguous player name/team fallback; not merged.")
            self._store_unresolved(result, {"date_of_birth": date_of_birth})
            return result

        result = ProviderPlayerMappingResult(provider_name, None, None, player_name, team, "unresolved", False, "Missing provider ID and no safe canonical fallback.")
        self._store_unresolved(result, {"date_of_birth": date_of_birth})
        return result

    def _lookup_provider_id(self, provider_name: str, provider_player_id: str) -> dict[str, Any] | None:
        if self.db_path is None:
            return None
        table = safe_read_table(self.db_path, "provider_player_ids")
        if table.empty:
            return None
        rows = table[(table["provider_name"] == provider_name) & (table["provider_player_id"] == provider_player_id)]
        return None if rows.empty else rows.iloc[0].to_dict()

    def _store_provider_mapping(self, provider_name: str, provider_player_id: str, canonical_id: str, player_name: str | None, team: str | None, confidence_label: str) -> None:
        if self.db_path is None:
            return
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO provider_player_ids
                    (provider_name, provider_player_id, canonical_player_id, player_name, team, confidence_label, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (provider_name, provider_player_id, canonical_id, player_name, team, confidence_label, utc_now()),
            )
            conn.commit()

    def _name_candidates(self, player_name: str | None, team: str | None) -> list[dict[str, Any]]:
        if self.db_path is None or not player_name:
            return []
        provider_rows = safe_read_table(self.db_path, "provider_player_ids")
        if provider_rows.empty:
            return []
        key = make_player_key(player_name)
        rows = provider_rows[provider_rows["player_name"].fillna("").map(make_player_key) == key]
        if team:
            rows = rows[rows["team"].fillna("").str.lower() == team.lower()]
        return rows.to_dict(orient="records")

    def _store_unresolved(self, result: ProviderPlayerMappingResult, raw_record: Mapping[str, Any]) -> None:
        if self.db_path is None:
            return
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO unresolved_player_mappings
                    (provider_name, provider_player_id, player_name, team, warning, raw_record_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.provider_name,
                    result.provider_player_id,
                    result.player_name,
                    result.team,
                    result.warning,
                    json_dumps(dict(raw_record)),
                    utc_now(),
                ),
            )
            conn.commit()


def write_unresolved_player_report(db_path: str | Path, path: str | Path = "reports/unresolved_player_mappings.csv") -> None:
    rows = safe_read_table(db_path, "unresolved_player_mappings")
    write_csv_report(path, rows.to_dict(orient="records") if not rows.empty else [], [
        "provider_name", "provider_player_id", "player_name", "team", "warning", "raw_record_json", "created_at"
    ])


def write_player_mapping_report(db_path: str | Path, path: str | Path = "reports/player_mapping_report.csv") -> None:
    rows = safe_read_table(db_path, "provider_player_ids")
    write_csv_report(path, rows.to_dict(orient="records") if not rows.empty else [], [
        "provider_name", "provider_player_id", "canonical_player_id", "player_name", "team", "confidence_label", "created_at"
    ])
