from src.entity_resolution.player_mapper import (
    CONFIDENCE_EXACT_PROVIDER_ID,
    CONFIDENCE_HIGH,
    CONFIDENCE_MEDIUM,
    CanonicalPlayerRecord,
    PlayerMapper,
    make_player_key,
    normalize_player_name,
)


def _players() -> list[CanonicalPlayerRecord]:
    return [
        CanonicalPlayerRecord(
            canonical_player_id="p_001",
            display_name="Alex Morgan",
            known_aliases=["A. Morgan"],
            provider_ids={"statsbomb": "sb_1", "wyscout": None, "local": "loc_1", "news": None},
            nationality="USA",
            primary_position="Forward",
            current_team="San Diego Wave",
        ),
        CanonicalPlayerRecord(
            canonical_player_id="p_002",
            display_name="Sam Kerr",
            known_aliases=["S. Kerr"],
            provider_ids={"statsbomb": "sb_2", "wyscout": None, "local": "loc_2", "news": None},
            nationality="Australia",
            primary_position="Forward",
            current_team="Chelsea",
        ),
    ]


def test_player_mapper_exact_provider_id_match() -> None:
    mapper = PlayerMapper(_players())

    result = mapper.resolve("Unknown Display", provider_ids={"statsbomb": "sb_1"})

    assert result.matched is True
    assert result.canonical_player_id == "p_001"
    assert result.confidence_level == CONFIDENCE_EXACT_PROVIDER_ID
    assert result.safe_for_player_elo_update is True


def test_player_mapper_exact_name_and_context_matches() -> None:
    mapper = PlayerMapper(_players())

    exact = mapper.resolve(" A.   Morgan ")
    contextual = mapper.resolve("Sam Kerr", team="Chelsea", season="2024")

    assert normalize_player_name(" A.   Morgan ") == "A. Morgan"
    assert make_player_key("A. Morgan") == make_player_key("a morgan")
    assert exact.canonical_player_id == "p_001"
    assert exact.confidence_level == CONFIDENCE_HIGH
    assert contextual.canonical_player_id == "p_002"
    assert contextual.confidence_level == CONFIDENCE_HIGH


def test_player_mapper_name_nationality_position_medium_confidence() -> None:
    players = [
        CanonicalPlayerRecord("p_010", "Jordan Smith", nationality="USA", primary_position="Forward"),
        CanonicalPlayerRecord("p_011", "Jordan Smith", nationality="England", primary_position="Midfielder"),
    ]
    mapper = PlayerMapper(players)

    result = mapper.resolve("Jordan Smith", nationality="England", position="Midfielder")

    assert result.matched is True
    assert result.canonical_player_id == "p_011"
    assert result.confidence_level == CONFIDENCE_MEDIUM
    assert result.safe_for_player_elo_update is False
