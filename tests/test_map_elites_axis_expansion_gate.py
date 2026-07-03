from src.evo_dev.map_elites import CellEvidence, create_production_archive


def _populate_archive(archive):
    for cell in archive.cells.values():
        archive.update_evidence(cell.cell_id, CellEvidence(matches=80, distinct_teams=12, competitions=2))
        cell.elite = object()


def test_deferred_axes_cannot_expand_production_archive_directly() -> None:
    archive = create_production_archive()
    _populate_archive(archive)

    decision = archive.expansion_gate(
        "manager_change_context",
        ("recent", "settled"),
        shadow_archive_improved=True,
        validation_degraded=False,
        complexity_acceptable=True,
    )

    assert decision["allowed_for_production"] is False
    assert decision["must_use_shadow_archive"] is True
    assert decision["reason"] == "axis_requires_shadow_or_replacement"


def test_axis_expansion_gate_blocks_archive_growth_above_24_cells() -> None:
    archive = create_production_archive()
    _populate_archive(archive)

    decision = archive.expansion_gate(
        "non_deferred_small_axis",
        ("a", "b"),
        shadow_archive_improved=True,
        validation_degraded=False,
        complexity_acceptable=True,
    )

    assert decision["direct_cell_count"] == 36
    assert decision["allowed_for_production"] is False
    assert decision["must_use_shadow_archive"] is True


def test_axis_expansion_gate_requires_population_and_evidence() -> None:
    archive = create_production_archive()

    decision = archive.expansion_gate(
        "non_deferred_axis",
        ("a",),
        shadow_archive_improved=True,
        validation_degraded=False,
        complexity_acceptable=True,
    )

    assert decision["allowed_for_production"] is False
    assert decision["current_archive_populated_ratio"] == 0
