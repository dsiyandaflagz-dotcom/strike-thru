from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import groupby
from typing import Any, Mapping, Sequence

from .bo_selector import rank_valid_candidates


@dataclass(frozen=True)
class NicheBOResult:
    niche_key: str
    rankings: list[dict[str, Any]]
    benchmark_backup_only: bool = True
    replaces_map_elites: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def group_candidates_by_niche(candidates: Sequence[Mapping[str, Any]], niche_key: str = "niche") -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for candidate in candidates:
        key = str(candidate.get(niche_key, candidate.get("competition", "default")))
        grouped.setdefault(key, []).append(dict(candidate))
    return grouped


def rank_candidates_by_niche(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
    *,
    niche_key: str = "niche",
) -> list[NicheBOResult]:
    """Run separate safe BO rankings by niche as a benchmark/backup mode."""
    if (config or {}).get("replace_map_elites", False):
        raise ValueError("NicheBO may not replace MAP-Elites unless explicitly governed in a later phase.")

    grouped = group_candidates_by_niche(candidates, niche_key=niche_key)
    results: list[NicheBOResult] = []
    for key in sorted(grouped):
        rankings = [ranking.to_dict() for ranking in rank_valid_candidates(grouped[key], history, config)]
        results.append(NicheBOResult(
            niche_key=key,
            rankings=rankings,
            benchmark_backup_only=True,
            replaces_map_elites=False,
        ))
    return results


def select_per_niche(
    candidates: Sequence[Mapping[str, Any]],
    history: Mapping[str, Any] | list[Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None,
    *,
    niche_key: str = "niche",
) -> list[dict[str, Any]]:
    selections: list[dict[str, Any]] = []
    for result in rank_candidates_by_niche(candidates, history, config, niche_key=niche_key):
        if result.rankings:
            selections.append(result.rankings[0])
    return selections
