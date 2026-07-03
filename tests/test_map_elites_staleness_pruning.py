from src.evo_dev.map_elites import (
    STALENESS_GENERATION_LIMIT,
    CellEvidence,
    create_production_archive,
)


def _candidate(score):
    return {
        "candidate_id": "candidate",
        "genome_version": "v1",
        "valid": True,
        "protected_hub_checks_passed": True,
        "leakage_flag": False,
        "cell_objective": score,
        "complexity_penalty": 0.01,
    }


def test_stale_empty_cells_are_marked_after_20_generations() -> None:
    archive = create_production_archive()

    report = archive.review_staleness(generation=STALENESS_GENERATION_LIMIT, global_baseline_score=0.70)

    assert report["stale_cells"]
    first = archive.cells[report["stale_cells"][0]]
    assert first.status == "stale"


def test_below_baseline_elite_is_pruned_after_20_generations() -> None:
    archive = create_production_archive()
    cell_id = next(iter(archive.cells))
    archive.update_evidence(cell_id, CellEvidence(matches=80, distinct_teams=12, competitions=2))
    assert archive.try_replace_elite(cell_id, _candidate(score=0.60)) is True

    report = archive.review_staleness(generation=STALENESS_GENERATION_LIMIT, global_baseline_score=0.70)

    assert cell_id in report["pruned_cells"]
    assert archive.cells[cell_id].elite is None
    assert archive.cells[cell_id].status == "pruned"
