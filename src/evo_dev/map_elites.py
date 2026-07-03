from __future__ import annotations

from dataclasses import asdict, dataclass, field
from itertools import product
from typing import Any, Mapping


MAXIMUM_TOTAL_CELLS = 24
INITIAL_ACTIVE_AXES = {
    "data_coverage_level": ("low", "medium", "high"),
    "match_type": ("league_or_group", "knockout_or_cup"),
    "draw_probability_bucket": ("low_draw", "medium_draw", "high_draw"),
}
DEFERRED_AXES = {
    "competition_type",
    "home_away_neutral_context",
    "favourite_strength_bucket",
    "manager_change_context",
    "lineup_availability",
    "event_data_availability",
    "domestic_vs_international",
    "low_data_vs_high_data_teams",
}
MINIMUM_MATCHES_PER_CELL_BEFORE_SPECIALIST_CLAIM = 50
PREFERRED_MATCHES_PER_CELL = 150
MINIMUM_DISTINCT_TEAMS_PER_CELL = 10
MINIMUM_COMPETITIONS_PER_CELL_WHERE_APPLICABLE = 2
STALENESS_GENERATION_LIMIT = 20
ARCHIVE_REVIEW_FREQUENCY_GENERATIONS = 10
MAXIMUM_SHADOW_ARCHIVES = 2


@dataclass(frozen=True)
class CellEvidence:
    matches: int = 0
    distinct_teams: int = 0
    competitions: int = 0

    @property
    def sufficient_for_specialist_claim(self) -> bool:
        return (
            self.matches >= MINIMUM_MATCHES_PER_CELL_BEFORE_SPECIALIST_CLAIM
            and self.distinct_teams >= MINIMUM_DISTINCT_TEAMS_PER_CELL
            and self.competitions >= MINIMUM_COMPETITIONS_PER_CELL_WHERE_APPLICABLE
        )

    def to_dict(self) -> dict[str, int | bool]:
        return {
            "matches": self.matches,
            "distinct_teams": self.distinct_teams,
            "competitions": self.competitions,
            "sufficient_for_specialist_claim": self.sufficient_for_specialist_claim,
        }


@dataclass(frozen=True)
class CellElite:
    candidate_id: str
    genome_version: str
    objective_score: float
    metrics: dict[str, float]
    complexity_penalty: float
    data_coverage: float
    validation_split_version: str
    promotion_eligibility_status: str = "must_pass_champion_challenger_gates"
    can_promote_directly: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MapElitesCell:
    cell_id: str
    axis_values: dict[str, str]
    evidence: CellEvidence = field(default_factory=CellEvidence)
    elite: CellElite | None = None
    status: str = "insufficient_evidence"
    stale_generations: int = 0
    pruned: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "cell_id": self.cell_id,
            "axis_values": dict(self.axis_values),
            "evidence": self.evidence.to_dict(),
            "elite": self.elite.to_dict() if self.elite else None,
            "status": self.status,
            "stale_generations": self.stale_generations,
            "pruned": self.pruned,
        }


@dataclass
class MapElitesArchive:
    axes: dict[str, tuple[str, ...]] = field(default_factory=lambda: dict(INITIAL_ACTIVE_AXES))
    maximum_total_cells: int = MAXIMUM_TOTAL_CELLS
    cells: dict[str, MapElitesCell] = field(default_factory=dict)
    shadow: bool = False
    shadow_name: str | None = None
    stale_cells: list[str] = field(default_factory=list)
    pruned_cells: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.cells:
            self.cells = _build_cells(self.axes)
        if not self.shadow and len(self.cells) > self.maximum_total_cells:
            raise ValueError("Production MAP-Elites archive cannot exceed 24 active cells.")

    @property
    def active_cell_count(self) -> int:
        return len(self.cells)

    def cell_for(self, axis_values: Mapping[str, str]) -> MapElitesCell:
        cell_id = make_cell_id({axis: str(axis_values[axis]) for axis in self.axes})
        return self.cells[cell_id]

    def update_evidence(self, cell_id: str, evidence: CellEvidence) -> None:
        cell = self.cells[cell_id]
        cell.evidence = evidence
        cell.status = "active" if evidence.sufficient_for_specialist_claim else "insufficient_evidence"

    def try_replace_elite(
        self,
        cell_id: str,
        candidate: Mapping[str, Any],
        *,
        global_validation_tolerance: float = 0.02,
    ) -> bool:
        cell = self.cells[cell_id]
        if not _candidate_can_replace(candidate):
            return False
        if float(candidate.get("global_validation_delta", 0.0) or 0.0) > global_validation_tolerance:
            return False
        current_score = cell.elite.objective_score if cell.elite else float("-inf")
        candidate_score = float(candidate.get("cell_objective", candidate.get("objective_score", float("-inf"))) or float("-inf"))
        if candidate_score <= current_score:
            return False
        cell.elite = CellElite(
            candidate_id=str(candidate["candidate_id"]),
            genome_version=str(candidate.get("genome_version", "unknown")),
            objective_score=candidate_score,
            metrics=dict(candidate.get("metrics", {})),
            complexity_penalty=float(candidate.get("complexity_penalty", 0.0) or 0.0),
            data_coverage=float(candidate.get("data_coverage", 0.0) or 0.0),
            validation_split_version=str(candidate.get("validation_split_version", "unknown")),
            promotion_eligibility_status="shadow_archive_diagnostic_only" if self.shadow else "must_pass_champion_challenger_gates",
            can_promote_directly=False,
        )
        if cell.evidence.sufficient_for_specialist_claim:
            cell.status = "active"
        return True

    def review_staleness(self, *, generation: int, global_baseline_score: float) -> dict[str, list[str]]:
        if generation % ARCHIVE_REVIEW_FREQUENCY_GENERATIONS != 0 and generation < STALENESS_GENERATION_LIMIT:
            return {"stale_cells": list(self.stale_cells), "pruned_cells": list(self.pruned_cells)}
        for cell_id, cell in self.cells.items():
            if cell.elite is None or not cell.evidence.sufficient_for_specialist_claim:
                cell.stale_generations += STALENESS_GENERATION_LIMIT if generation >= STALENESS_GENERATION_LIMIT else 1
            elif cell.elite.objective_score < global_baseline_score:
                cell.stale_generations += STALENESS_GENERATION_LIMIT if generation >= STALENESS_GENERATION_LIMIT else 1
            else:
                cell.stale_generations = 0
            if cell.stale_generations >= STALENESS_GENERATION_LIMIT:
                cell.status = "stale"
                if cell_id not in self.stale_cells:
                    self.stale_cells.append(cell_id)
                if cell.elite and cell.elite.objective_score < global_baseline_score:
                    cell.elite = None
                    cell.pruned = True
                    cell.status = "pruned"
                    if cell_id not in self.pruned_cells:
                        self.pruned_cells.append(cell_id)
        return {"stale_cells": list(self.stale_cells), "pruned_cells": list(self.pruned_cells)}

    def expansion_gate(self, new_axis: str, buckets: tuple[str, ...], shadow_archive_improved: bool = False,
                       validation_degraded: bool = False, complexity_acceptable: bool = True) -> dict[str, Any]:
        populated = [cell for cell in self.cells.values() if cell.elite is not None or cell.evidence.matches > 0]
        populated_ratio = len(populated) / max(1, len(self.cells))
        enough_evidence = [
            cell for cell in populated
            if cell.evidence.matches >= MINIMUM_MATCHES_PER_CELL_BEFORE_SPECIALIST_CLAIM
        ]
        enough_evidence_ratio = len(enough_evidence) / max(1, len(populated))
        direct_cell_count = len(self.cells) * len(buckets)
        can_direct_expand = (
            new_axis not in DEFERRED_AXES
            and populated_ratio >= 0.70
            and enough_evidence_ratio >= 0.70
            and shadow_archive_improved
            and direct_cell_count <= self.maximum_total_cells
            and not validation_degraded
            and complexity_acceptable
        )
        return {
            "allowed_for_production": can_direct_expand,
            "must_use_shadow_archive": not can_direct_expand,
            "new_axis": new_axis,
            "direct_cell_count": direct_cell_count,
            "current_archive_populated_ratio": populated_ratio,
            "evidence_ratio": enough_evidence_ratio,
            "reason": "production_axis_expansion_allowed" if can_direct_expand else "axis_requires_shadow_or_replacement",
        }

    def create_shadow_archive(self, name: str, axes: dict[str, tuple[str, ...]]) -> "MapElitesArchive":
        return MapElitesArchive(axes=axes, maximum_total_cells=self.maximum_total_cells, shadow=True, shadow_name=name)


@dataclass
class ShadowArchiveRegistry:
    maximum_shadow_archives: int = MAXIMUM_SHADOW_ARCHIVES
    archives: dict[str, MapElitesArchive] = field(default_factory=dict)

    def add_shadow_archive(self, archive: MapElitesArchive) -> None:
        if not archive.shadow:
            raise ValueError("Only shadow archives may be added to the shadow registry.")
        if archive.shadow_name is None:
            raise ValueError("Shadow archive requires a shadow_name.")
        if archive.shadow_name not in self.archives and len(self.archives) >= self.maximum_shadow_archives:
            raise ValueError("Maximum shadow archive count exceeded.")
        self.archives[archive.shadow_name] = archive


def create_production_archive() -> MapElitesArchive:
    return MapElitesArchive()


def make_cell_id(axis_values: Mapping[str, str]) -> str:
    return "|".join(f"{axis}={axis_values[axis]}" for axis in sorted(axis_values))


def _build_cells(axes: Mapping[str, tuple[str, ...]]) -> dict[str, MapElitesCell]:
    cells: dict[str, MapElitesCell] = {}
    axis_names = list(axes)
    for values in product(*(axes[axis] for axis in axis_names)):
        axis_values = dict(zip(axis_names, values))
        cell_id = make_cell_id(axis_values)
        cells[cell_id] = MapElitesCell(cell_id=cell_id, axis_values=axis_values)
    return cells


def _candidate_can_replace(candidate: Mapping[str, Any]) -> bool:
    return (
        bool(candidate.get("valid", False))
        and bool(candidate.get("protected_hub_checks_passed", False))
        and not bool(candidate.get("leakage_flag", False))
        and float(candidate.get("complexity_penalty", 0.0) or 0.0) <= float(candidate.get("max_complexity_penalty", 1.0) or 1.0)
        and not bool(candidate.get("shadow_archive_direct_promotion", False))
    )
