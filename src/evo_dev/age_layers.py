from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping


YOUTH_GRACE_GENERATIONS = 3
YOUNG_LAYER_MAX_AGE = 5
MATURE_LAYER_MAX_AGE = 20


@dataclass(frozen=True)
class AgeLayerDecision:
    candidate_id: str
    age: int
    layer: str
    youth_protected: bool
    can_retire: bool
    champion_protected: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def assign_age_layer(age: int) -> str:
    if age <= YOUNG_LAYER_MAX_AGE:
        return "young"
    if age <= MATURE_LAYER_MAX_AGE:
        return "mature"
    return "senior"


def evaluate_age_layer_candidate(
    candidate: Mapping[str, Any],
    *,
    current_generation: int,
    weak_candidate_threshold: float = 0.0,
) -> AgeLayerDecision:
    candidate_id = str(candidate.get("candidate_id", candidate.get("candidate_name", "candidate")))
    raw_created_generation = candidate.get("created_generation", current_generation)
    created_generation = current_generation if raw_created_generation is None else int(raw_created_generation)
    age = max(0, current_generation - created_generation)
    layer = assign_age_layer(age)
    is_champion = bool(candidate.get("is_champion", False))
    valid = bool(candidate.get("valid", candidate.get("validity_first_checks_passed", False)))
    leakage_free = not bool(candidate.get("leakage_flag", False))
    score = float(candidate.get("fitness_delta", candidate.get("quality_delta", 0.0)) or 0.0)
    youth_protected = layer == "young" and age < YOUTH_GRACE_GENERATIONS

    if is_champion:
        return AgeLayerDecision(candidate_id, age, layer, False, False, True, "old_champion_remains_protected")
    if youth_protected:
        return AgeLayerDecision(candidate_id, age, layer, True, False, False, "young_candidate_in_grace_period")
    if not valid or not leakage_free:
        return AgeLayerDecision(candidate_id, age, layer, False, True, False, "invalid_or_leaky_candidate_can_retire")
    if layer == "young" and score < weak_candidate_threshold:
        return AgeLayerDecision(candidate_id, age, layer, False, True, False, "weak_young_candidate_retired_after_grace_period")
    return AgeLayerDecision(candidate_id, age, layer, False, False, False, "candidate_competes_with_same_age_layer")


def filter_retirable_candidates(candidates: list[Mapping[str, Any]], *, current_generation: int) -> list[str]:
    retired: list[str] = []
    for candidate in candidates:
        decision = evaluate_age_layer_candidate(candidate, current_generation=current_generation)
        if decision.can_retire:
            retired.append(decision.candidate_id)
    return retired
