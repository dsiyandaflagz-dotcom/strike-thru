from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class SquadSnapshot:
    team: str
    snapshot_date: str
    source: str
    players: list[str] = field(default_factory=list)
    coverage_status: str = "missing"
    warning: str = "Squad data missing; player-level squad features disabled."

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_squad_snapshot(team: str, snapshot_date: str, source: str | None = None, players: list[str] | None = None) -> SquadSnapshot:
    if not players:
        return SquadSnapshot(team=team, snapshot_date=snapshot_date, source=source or "none")
    return SquadSnapshot(
        team=team,
        snapshot_date=snapshot_date,
        source=source or "manual_csv",
        players=list(players),
        coverage_status="available",
        warning="",
    )


def squad_features(snapshot: SquadSnapshot) -> dict[str, Any]:
    if snapshot.coverage_status != "available":
        return {
            "team": snapshot.team,
            "player_level_squad_features_enabled": False,
            "coverage_status": snapshot.coverage_status,
            "warning": snapshot.warning,
        }
    return {
        "team": snapshot.team,
        "player_level_squad_features_enabled": True,
        "squad_player_count": len(snapshot.players),
        "coverage_status": snapshot.coverage_status,
        "warning": "",
    }

