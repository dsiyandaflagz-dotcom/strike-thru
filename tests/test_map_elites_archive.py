from src.evo_dev.map_elites import (
    CellEvidence,
    create_production_archive,
)


def _valid_candidate(candidate_id="candidate_a", score=0.75):
    return {
        "candidate_id": candidate_id,
        "genome_version": "v1",
        "valid": True,
        "protected_hub_checks_passed": True,
        "leakage_flag": False,
        "cell_objective": score,
        "global_validation_delta": 0.0,
        "metrics": {"log_loss": 0.68},
        "complexity_penalty": 0.02,
        "max_complexity_penalty": 1.0,
        "data_coverage": 0.90,
        "validation_split_version": "chronological_v1",
    }


def test_map_elites_archive_starts_with_18_cells() -> None:
    archive = create_production_archive()

    assert archive.active_cell_count == 18
    assert len(archive.axes) == 3
    assert set(archive.axes) == {"data_coverage_level", "match_type", "draw_probability_bucket"}


def test_minimum_evidence_prevents_weak_specialist_claim() -> None:
    archive = create_production_archive()
    cell_id = next(iter(archive.cells))

    archive.update_evidence(cell_id, CellEvidence(matches=20, distinct_teams=5, competitions=1))

    assert archive.cells[cell_id].status == "insufficient_evidence"
    assert archive.cells[cell_id].evidence.sufficient_for_specialist_claim is False


def test_cell_elite_replacement_requires_valid_candidate_and_gates() -> None:
    archive = create_production_archive()
    cell_id = next(iter(archive.cells))
    archive.update_evidence(cell_id, CellEvidence(matches=60, distinct_teams=12, competitions=2))

    assert archive.try_replace_elite(cell_id, _valid_candidate()) is True
    assert archive.cells[cell_id].elite.can_promote_directly is False
    assert archive.cells[cell_id].elite.promotion_eligibility_status == "must_pass_champion_challenger_gates"

    worse = _valid_candidate("candidate_b", score=0.70)
    assert archive.try_replace_elite(cell_id, worse) is False
    leaky = _valid_candidate("candidate_c", score=0.90)
    leaky["leakage_flag"] = True
    assert archive.try_replace_elite(cell_id, leaky) is False
