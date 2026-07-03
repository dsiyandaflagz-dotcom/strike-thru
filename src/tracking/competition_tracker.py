from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import safe_read_table, upsert_dataframe
from src.database.schema import create_schema

from .top5_config import Top5LeagueConfig


class CompetitionTracker:
    def __init__(self, config: dict[str, Any], db_path: str | Path):
        self.config = config
        self.db_path = Path(db_path)
        create_schema(self.db_path)

    def sync_tracked_competitions(self, season: str, as_of_date: str | None = None) -> pd.DataFrame:
        now = datetime.now(timezone.utc).isoformat()
        rows = []
        for competition in Top5LeagueConfig(self.config).get_enabled_competitions():
            rows.append({
                "competition_key": competition.competition_key,
                "display_name": competition.display_name,
                "country": competition.country,
                "continent": competition.continent,
                "confederation": competition.confederation,
                "competition_type": competition.competition_type,
                "season": season,
                "enabled": int(competition.enabled),
                "primary_source_id": _priority(self.config, "fixtures"),
                "fallback_source_ids": ",".join(_priorities(self.config, "fixtures")[1:]),
                "coverage_status": "unverified",
                "last_fixture_sync_at": as_of_date or now,
                "last_result_sync_at": "",
                "last_live_sync_at": "",
                "created_at": now,
                "updated_at": now,
            })
        frame = pd.DataFrame(rows)
        upsert_dataframe(self.db_path, "tracked_competitions", frame, ["competition_key", "season"])
        return frame

    def update_competition_coverage(self) -> pd.DataFrame:
        competitions = safe_read_table(self.db_path, "tracked_competitions")
        if competitions.empty:
            return competitions
        fixtures = safe_read_table(self.db_path, "tracked_fixtures")
        counts = fixtures.groupby("competition_key").size().to_dict() if not fixtures.empty and "competition_key" in fixtures else {}
        competitions["coverage_status"] = competitions["competition_key"].map(lambda key: "partial" if counts.get(key, 0) else "missing")
        return competitions

    def get_active_tracked_competitions(self) -> pd.DataFrame:
        competitions = safe_read_table(self.db_path, "tracked_competitions")
        if competitions.empty:
            return pd.DataFrame(columns=["competition_key", "display_name", "coverage_status"])
        return competitions[competitions["enabled"].fillna(0).astype(int) == 1].copy()

    def generate_competition_tracking_report(self, path: str | Path = "reports/top5_tracking_report.md") -> Path:
        competitions = self.get_active_tracked_competitions()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# Top 5 Tracking Report", "", f"Competitions tracked: {len(competitions)}", ""]
        if competitions.empty:
            lines.append("No tracked competitions are active.")
        else:
            for row in competitions.itertuples():
                lines.append(f"- {row.display_name}: {getattr(row, 'coverage_status', 'unverified')}")
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return target


def _priorities(config: dict[str, Any], layer: str) -> list[str]:
    tracking = config.get("tracking", {}) or {}
    return list((tracking.get("source_priority", {}) or {}).get(layer, []))


def _priority(config: dict[str, Any], layer: str) -> str:
    priorities = _priorities(config, layer)
    return priorities[0] if priorities else "manual_csv"

