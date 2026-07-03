from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class TeamContextSnapshot:
    team: str
    snapshot_date: str
    features: dict[str, Any] = field(default_factory=dict)
    missing_data_warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_team_context_snapshot(team: str, snapshot_date: str, **features: Any) -> TeamContextSnapshot:
    warnings = [key for key, value in features.items() if value is None]
    return TeamContextSnapshot(
        team=team,
        snapshot_date=snapshot_date,
        features={key: value for key, value in features.items() if value is not None},
        missing_data_warnings=[f"{key} missing; feature disabled." for key in warnings],
    )

