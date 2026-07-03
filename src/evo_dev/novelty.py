from __future__ import annotations

from dataclasses import asdict, dataclass
from math import sqrt
from typing import Any, Mapping, Sequence


DEFAULT_STAGNATION_THRESHOLD = 3


@dataclass(frozen=True)
class NoveltyDecision:
    active: bool
    accepted: bool
    novelty_score: float
    reason: str
    warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def novelty_is_active(stagnation_state: Mapping[str, Any], threshold: int = DEFAULT_STAGNATION_THRESHOLD) -> bool:
    return int(stagnation_state.get("champion_stagnation_generations", 0) or 0) >= threshold


def behaviour_novelty_score(
    behaviour_vector: Sequence[float],
    archive_vectors: Sequence[Sequence[float]],
) -> float:
    if not archive_vectors:
        return 1.0
    distances = [_euclidean(behaviour_vector, vector) for vector in archive_vectors]
    return float(sum(distances) / len(distances))


def evaluate_novelty_candidate(
    candidate: Mapping[str, Any],
    behaviour_vector: Sequence[float],
    archive_vectors: Sequence[Sequence[float]],
    stagnation_state: Mapping[str, Any],
    *,
    minimum_useful_novelty: float = 0.05,
) -> NoveltyDecision:
    active = novelty_is_active(stagnation_state)
    if not active:
        return NoveltyDecision(False, False, 0.0, "novelty_inactive_without_stagnation", [])

    warnings: list[str] = []
    if not candidate.get("valid", candidate.get("validity_first_checks_passed", False)):
        warnings.append("invalid_candidate")
    if not candidate.get("protected_hub_checks_passed", False):
        warnings.append("protected_hub_checks_not_passed")
    if candidate.get("leakage_flag", False):
        warnings.append("leakage_flag")
    if candidate.get("superficial_change", False):
        warnings.append("superficial_novelty")
    if candidate.get("useless_change", False):
        warnings.append("useless_novelty")

    score = behaviour_novelty_score(behaviour_vector, archive_vectors)
    if score < minimum_useful_novelty:
        warnings.append("novelty_below_useful_threshold")

    accepted = not warnings
    reason = "valid_novelty_candidate" if accepted else "novelty_rejected_by_guardrails"
    return NoveltyDecision(active, accepted, score, reason, warnings)


def _euclidean(left: Sequence[float], right: Sequence[float]) -> float:
    length = min(len(left), len(right))
    if length == 0:
        return 0.0
    return sqrt(sum((float(left[index]) - float(right[index])) ** 2 for index in range(length)))
