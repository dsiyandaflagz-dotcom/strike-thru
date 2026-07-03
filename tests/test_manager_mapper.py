from src.entity_resolution.manager_mapper import (
    CONFIDENCE_AMBIGUOUS,
    CONFIDENCE_EXACT_NAME,
    CONFIDENCE_UNMATCHED,
    ManagerMapper,
    ManagerRecord,
    make_manager_key,
    normalize_manager_name,
)


def test_manager_mapper_normalizes_names_and_accents() -> None:
    assert normalize_manager_name("  Pep   Guardiola ") == "Pep Guardiola"
    assert make_manager_key("José Mourinho") == make_manager_key("Jose Mourinho")


def test_manager_mapper_links_to_team_and_date_range() -> None:
    mapper = ManagerMapper([
        ManagerRecord(
            manager_id="m_1",
            display_name="Pep Guardiola",
            known_aliases=("P. Guardiola",),
            team="Manchester City",
            start_date="2016-07-01",
            end_date=None,
        )
    ])

    result = mapper.resolve("P. Guardiola", team="Manchester City", match_date="2024-01-01")
    link = mapper.link_to_team("Pep Guardiola", "Manchester City", "2016-07-01", None, "manual")

    assert result.matched is True
    assert result.confidence_level == CONFIDENCE_EXACT_NAME
    assert result.manager_id == "m_1"
    assert link.uncertain is False
    assert link.manager_id == "m_1"


def test_manager_mapper_flags_ambiguous_records() -> None:
    mapper = ManagerMapper([
        ManagerRecord("m_1", "Alex Smith", team="Team A"),
        ManagerRecord("m_2", "Alex Smith", team="Team B"),
    ])

    result = mapper.resolve("Alex Smith")

    assert result.matched is False
    assert result.confidence_level == CONFIDENCE_AMBIGUOUS
    assert result.uncertain is True


def test_manager_mapper_does_not_use_future_manager_tenure() -> None:
    mapper = ManagerMapper([
        ManagerRecord(
            manager_id="m_future",
            display_name="Future Coach",
            team="Team A",
            start_date="2025-01-01",
            end_date=None,
        )
    ])

    result = mapper.resolve("Future Coach", team="Team A", match_date="2024-01-01")

    assert result.matched is False
    assert result.confidence_level == CONFIDENCE_UNMATCHED


def test_manager_team_link_without_date_is_uncertain() -> None:
    mapper = ManagerMapper([ManagerRecord("m_1", "Coach A", team="Team A")])

    link = mapper.link_to_team("Coach A", "Team A")

    assert link.uncertain is True
    assert "Missing start date" in link.warning

