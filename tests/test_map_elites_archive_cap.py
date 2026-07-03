import pytest

from src.evo_dev.map_elites import (
    MAXIMUM_SHADOW_ARCHIVES,
    MAXIMUM_TOTAL_CELLS,
    CellEvidence,
    MapElitesArchive,
    ShadowArchiveRegistry,
    create_production_archive,
)


def test_production_archive_cannot_exceed_24_cells() -> None:
    axes = {
        "data_coverage_level": ("low", "medium", "high"),
        "match_type": ("league_or_group", "knockout_or_cup"),
        "draw_probability_bucket": ("low_draw", "medium_draw", "high_draw"),
        "extra_axis": ("a", "b"),
    }

    with pytest.raises(ValueError, match="cannot exceed 24"):
        MapElitesArchive(axes=axes)


def test_shadow_archives_work_but_cannot_promote_directly() -> None:
    production = create_production_archive()
    shadow = production.create_shadow_archive(
        "manager_shadow",
        {
            "data_coverage_level": ("low", "medium", "high"),
            "manager_change_context": ("recent", "settled"),
        },
    )
    cell_id = next(iter(shadow.cells))
    shadow.update_evidence(cell_id, CellEvidence(matches=100, distinct_teams=20, competitions=3))
    replaced = shadow.try_replace_elite(cell_id, {
        "candidate_id": "shadow_candidate",
        "genome_version": "v1",
        "valid": True,
        "protected_hub_checks_passed": True,
        "leakage_flag": False,
        "cell_objective": 0.80,
        "complexity_penalty": 0.02,
    })

    assert replaced is True
    assert shadow.shadow is True
    assert shadow.cells[cell_id].elite.can_promote_directly is False
    assert shadow.cells[cell_id].elite.promotion_eligibility_status == "shadow_archive_diagnostic_only"


def test_shadow_archive_registry_is_capped() -> None:
    production = create_production_archive()
    registry = ShadowArchiveRegistry()
    registry.add_shadow_archive(production.create_shadow_archive("a", {"axis": ("x",)}))
    registry.add_shadow_archive(production.create_shadow_archive("b", {"axis": ("x",)}))

    assert len(registry.archives) == MAXIMUM_SHADOW_ARCHIVES
    with pytest.raises(ValueError, match="Maximum shadow archive count"):
        registry.add_shadow_archive(production.create_shadow_archive("c", {"axis": ("x",)}))


def test_archive_cap_constant_is_24() -> None:
    assert MAXIMUM_TOTAL_CELLS == 24
