from __future__ import annotations

from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class EvoDevRule:
    rule_id: str
    description: str
    enforcement: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


RULES = {
    "genome_is_recipe": EvoDevRule(
        "genome_is_recipe",
        "The genome encodes how to build a prediction system, not a final match prediction.",
        "Any direct prediction target is rejected.",
    ),
    "system_improvement_only": EvoDevRule(
        "system_improvement_only",
        "Evo-Dev may improve configuration only after validation.",
        "Candidate changes must pass validation and promotion gates.",
    ),
    "protected_hubs_immutable": EvoDevRule(
        "protected_hubs_immutable",
        "Protected hubs must never be mutated.",
        "Mutation checks deny protected targets.",
    ),
    "unknown_permission_denied": EvoDevRule(
        "unknown_permission_denied",
        "Unknown mutation permissions are denied by default.",
        "Only explicit allowed_mutation_permissions may change.",
    ),
    "no_fake_advanced_data": EvoDevRule(
        "no_fake_advanced_data",
        "Advanced football modules cannot be faked.",
        "Missing advanced inputs must produce warnings or neutral defaults.",
    ),
    "no_betting_no_odds": EvoDevRule(
        "no_betting_no_odds",
        "Betting, odds, bookmaker, and provider prediction fields are forbidden.",
        "Data-source and feature creation layers must block these fields.",
    ),
}


def list_rules() -> list[dict[str, str]]:
    return [RULES[key].to_dict() for key in sorted(RULES)]


def get_rule(rule_id: str) -> EvoDevRule:
    try:
        return RULES[rule_id]
    except KeyError as exc:
        raise ValueError(f"Unknown Evo-Dev rule: {rule_id}") from exc

