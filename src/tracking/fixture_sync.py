from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.data.fetching.source_fetcher import fetch_source
from src.database.db import safe_read_table, upsert_dataframe
from src.database.schema import create_schema


class FixtureSyncService:
    def __init__(self, config: dict[str, Any], data_sources_config: dict[str, Any], db_path: str | Path):
        self.config = config
        self.data_sources_config = data_sources_config
        self.db_path = Path(db_path)
        create_schema(self.db_path)

    def sync_fixtures_for_competition(self, competition_key: str, season: str, from_date: str | None, to_date: str | None, *, dry_run: bool = False) -> pd.DataFrame:
        source_name = _first_priority(self.config, "fixtures")
        fetch_result = fetch_source(source_name, self.data_sources_config, dry_run=dry_run, from_date=from_date, to_date=to_date)
        if dry_run:
            return pd.DataFrame([{"competition_key": competition_key, "season": season, "status": fetch_result.status, "warning": "; ".join(fetch_result.warnings)}])
        rows = self._rows_from_matches(competition_key, season, from_date, to_date, source_name)
        if rows.empty:
            return pd.DataFrame(columns=["competition_key", "status", "warning"])
        self.upsert_fixtures(rows)
        return rows

    def sync_today_fixtures(self, *, dry_run: bool = False) -> pd.DataFrame:
        today = datetime.now(timezone.utc).date().isoformat()
        return self.sync_upcoming_fixtures(0, dry_run=dry_run, from_date=today, to_date=today)

    def sync_upcoming_fixtures(self, days_ahead: int, *, dry_run: bool = False, from_date: str | None = None, to_date: str | None = None) -> pd.DataFrame:
        start = from_date or datetime.now(timezone.utc).date().isoformat()
        end = to_date or (datetime.now(timezone.utc).date() + timedelta(days=days_ahead)).isoformat()
        frames = []
        for competition in self.config.get("tracking", {}).get("top_5_major_leagues", []) or []:
            if competition.get("enabled", True):
                frames.append(self.sync_fixtures_for_competition(competition["competition_key"], "unknown", start, end, dry_run=dry_run))
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    def sync_recent_results(self, days_back: int, *, dry_run: bool = False) -> pd.DataFrame:
        start = (datetime.now(timezone.utc).date() - timedelta(days=days_back)).isoformat()
        end = datetime.now(timezone.utc).date().isoformat()
        return self.sync_upcoming_fixtures(0, dry_run=dry_run, from_date=start, to_date=end)

    def upsert_fixtures(self, frame: pd.DataFrame) -> None:
        if frame.empty:
            return
        upsert_dataframe(self.db_path, "tracked_fixtures", frame, ["source_id", "provider_match_id"])

    def mark_duplicate_fixtures(self) -> int:
        fixtures = safe_read_table(self.db_path, "tracked_fixtures")
        if fixtures.empty:
            return 0
        return int(fixtures.duplicated(subset=["source_id", "provider_match_id"]).sum())

    def record_fixture_provenance(self, source_id: str, provider_match_id: str) -> str:
        return f"{source_id}:{provider_match_id}"

    def _rows_from_matches(self, competition_key: str, season: str, from_date: str | None, to_date: str | None, source_name: str) -> pd.DataFrame:
        matches = safe_read_table(self.db_path, "matches")
        if matches.empty:
            return pd.DataFrame()
        frame = matches.copy()
        if from_date:
            frame = frame[frame["date"].astype(str) >= from_date]
        if to_date:
            frame = frame[frame["date"].astype(str) <= to_date]
        now = datetime.now(timezone.utc).isoformat()
        rows = []
        for row in frame.head(200).itertuples():
            provider_match_id = f"local-{row.match_id}"
            rows.append({
                "match_id": int(row.match_id),
                "provider_match_id": provider_match_id,
                "source_id": source_name,
                "competition_key": competition_key,
                "season": season,
                "match_date": str(row.date),
                "kickoff_time": "",
                "kickoff_timezone": "UTC",
                "home_team_id": int(getattr(row, "home_team_id", 0) or 0),
                "away_team_id": int(getattr(row, "away_team_id", 0) or 0),
                "venue": str(getattr(row, "stadium", "") or ""),
                "round": str(getattr(row, "round", "") or ""),
                "stage": "",
                "status": "final" if getattr(row, "home_score", None) is not None else "scheduled",
                "current_minute": None,
                "current_score_home": getattr(row, "home_score", None),
                "current_score_away": getattr(row, "away_score", None),
                "data_coverage_status": "partial",
                "prediction_readiness_status": "pre_match_context_available",
                "last_checked_at": now,
                "last_live_update_at": "",
                "final_confirmed_at": now if getattr(row, "home_score", None) is not None else "",
                "provenance_id": self.record_fixture_provenance(source_name, provider_match_id),
            })
        return pd.DataFrame(rows)


def _first_priority(config: dict[str, Any], layer: str) -> str:
    return ((config.get("tracking", {}) or {}).get("source_priority", {}) or {}).get(layer, ["manual_csv"])[0]

