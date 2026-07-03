from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from .candidate_lifecycle import CandidateLifecycleResult, load_champion_genome, run_candidate_lifecycle
from .candidate_pool import generate_candidate_pool, valid_pool_as_dicts
from .hybrid_evo_bo_selector import select_candidates
from .mutation import MUTATION_TARGET_TO_SECTION
from .optimizer_modes import normalize_optimizer_mode
from .promotion import promote_generation_winner
from .system_genome import SystemGenome


DEFAULT_MUTATION_TARGETS = [
    "elo_k_factor",
    "home_advantage",
    "rolling_windows",
    "manager_change_windows",
    "manager_change_weights",
    "feature_group_switches",
    "model_hyperparameters",
    "draw_correction",
    "calibration_method",
    "missing_data_penalties",
    "ensemble_weights_later",
    "advanced_module_weights_later",
]


def run_evolutionary_executive(
    *,
    generations: int,
    population_size: int,
    dry_run: bool = True,
    db_path: str | Path | None = "data/processed/football_intelligence.sqlite3",
    champion_path: str | Path | None = None,
    optimizer: str = "evo_dev_delayed_bo",
    selector: str = "lifecycle",
    budget: int | None = None,
) -> dict[str, Any]:
    optimizer_mode = normalize_optimizer_mode(optimizer)
    champion = load_champion_genome(champion_path)
    original_champion_hash = champion.reproducibility_hash()
    executive_run_id = f"evo-dev-exec-{uuid4().hex[:12]}"
    generation_summaries: list[dict[str, Any]] = []

    for generation_index in range(1, generations + 1):
        candidate_results = _run_generation(
            champion,
            generation_index=generation_index,
            population_size=budget or population_size,
            dry_run=dry_run,
            db_path=db_path,
            executive_run_id=executive_run_id,
            optimizer_mode=optimizer_mode,
            selector=selector,
        )
        promotion_outcome = promote_generation_winner(candidate_results)
        best_candidate = promotion_outcome.candidate_name
        if promotion_outcome.accepted and not dry_run and best_candidate:
            selected = next(result for result in candidate_results if result.candidate_name == best_candidate)
            champion = SystemGenome.from_dict(selected.mutation_result["genome"])

        generation_summaries.append({
            "generation": generation_index,
            "candidate_count": len(candidate_results),
            "evaluated_candidates": sum(1 for result in candidate_results if result.status == "evaluated"),
            "rejected_candidates": sum(1 for result in candidate_results if result.status == "rejected"),
            "selection_sources": sorted({result.selection_source for result in candidate_results}),
            "best_candidate": best_candidate,
            "promotion": promotion_outcome.to_dict(),
        })

    return {
        "run_id": executive_run_id,
        "dry_run": dry_run,
        "optimizer": optimizer_mode,
        "selector": selector,
        "budget": budget,
        "generations": generations,
        "population_size": population_size,
        "champion_hash_before": original_champion_hash,
        "champion_hash_after": champion.reproducibility_hash(),
        "champion_mutated_during_dry_run": dry_run and champion.reproducibility_hash() != original_champion_hash,
        "available_mutation_targets": list(DEFAULT_MUTATION_TARGETS),
        "target_section_map": dict(MUTATION_TARGET_TO_SECTION),
        "generation_summaries": generation_summaries,
    }


def _run_generation(
    champion: SystemGenome,
    *,
    generation_index: int,
    population_size: int,
    dry_run: bool,
    db_path: str | Path | None,
    executive_run_id: str,
    optimizer_mode: str,
    selector: str,
) -> list[CandidateLifecycleResult]:
    if selector == "hybrid_evo_bo":
        return _run_hybrid_generation(
            champion,
            generation_index=generation_index,
            population_size=population_size,
            dry_run=dry_run,
            db_path=db_path,
            executive_run_id=executive_run_id,
            optimizer_mode=optimizer_mode,
        )

    results: list[CandidateLifecycleResult] = []
    for candidate_index in range(population_size):
        target = DEFAULT_MUTATION_TARGETS[candidate_index % len(DEFAULT_MUTATION_TARGETS)]
        candidate_name = f"generation_{generation_index}_candidate_{candidate_index + 1}"
        result = run_candidate_lifecycle(
            candidate_name=candidate_name,
            champion_genome=champion,
            mutation_targets=[target],
            run_id=f"{executive_run_id}-g{generation_index}",
            db_path=db_path,
            dry_run=dry_run,
            step=generation_index + candidate_index,
        )
        results.append(result)
    return results


def _run_hybrid_generation(
    champion: SystemGenome,
    *,
    generation_index: int,
    population_size: int,
    dry_run: bool,
    db_path: str | Path | None,
    executive_run_id: str,
    optimizer_mode: str,
) -> list[CandidateLifecycleResult]:
    pool = generate_candidate_pool(
        champion,
        population_size=population_size,
        error_profile={"mistake_codes": ["UNDERPREDICTED_DRAW", "OVERCONFIDENT_FAVOURITE"]},
        archive_gaps=["draw_failures", "manager_changes", "neutral_venues"],
        resource_limits={"max_candidate_pool_size": population_size},
    )
    config = {
        "default_optimizer": optimizer_mode,
        "bo_activation_valid_evaluations": 50,
        "bo_activation_generations": 5,
        "bo_activation_stagnation_generations": 3,
        "generations_completed": generation_index,
        "bo_training_points": 50,
        "bo_min_training_points": 50,
    }
    history = {"valid_evaluations": 50 if optimizer_mode in {"bo", "niche_bo"} else max(0, (generation_index - 1) * population_size)}
    selection = select_candidates(
        valid_pool_as_dicts(pool),
        history,
        config,
        {"champion_stagnation_generations": 0},
        batch_size=1,
    )
    selected = selection.selected_candidates or []
    if not selected:
        return []

    results: list[CandidateLifecycleResult] = []
    for selected_index, selected_candidate in enumerate(selected, start=1):
        candidate = selected_candidate["candidate"]
        target = candidate.get("mutation_targets", ["elo_k_factor"])[0]
        result = run_candidate_lifecycle(
            candidate_name=f"generation_{generation_index}_selected_{selected_index}",
            champion_genome=champion,
            mutation_targets=[target],
            run_id=f"{executive_run_id}-g{generation_index}",
            db_path=db_path,
            dry_run=dry_run,
            selection_metadata={
                "selection_source": selected_candidate.get("selection_source", selection.selection_source),
                "optimizer_mode": optimizer_mode,
                "selection_reason": selected_candidate.get("selection_reason", "hybrid_evo_bo_selection"),
                "bo_activation_state": selection.bo_activation_state,
                "bo_acquisition_trace": selected_candidate.get("trace", {}),
                "candidate_lineage": candidate.get("lineage", {}),
            },
            step=generation_index + selected_index,
        )
        results.append(result)
    return results


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a validity-first Evo-Dev candidate lifecycle.")
    parser.add_argument("--generations", type=int, default=1)
    parser.add_argument("--population-size", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--db-path", default="data/processed/football_intelligence.sqlite3")
    parser.add_argument("--champion-path", default=None)
    parser.add_argument("--optimizer", default="evo-dev-delayed-bo")
    parser.add_argument("--selector", default="lifecycle")
    parser.add_argument("--budget", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    summary = run_evolutionary_executive(
        generations=max(1, args.generations),
        population_size=max(1, args.population_size),
        dry_run=bool(args.dry_run),
        db_path=args.db_path,
        champion_path=args.champion_path,
        optimizer=args.optimizer,
        selector=args.selector,
        budget=args.budget,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
