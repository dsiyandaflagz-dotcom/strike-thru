from src.entity_resolution.player_mapper import (
    CONFIDENCE_AMBIGUOUS,
    CONFIDENCE_UNMATCHED,
    CanonicalPlayerRecord,
    PlayerMapper,
)


def test_ambiguous_players_are_not_silently_merged() -> None:
    mapper = PlayerMapper([
        CanonicalPlayerRecord("p_1", "Alex Silva", current_team="Team A"),
        CanonicalPlayerRecord("p_2", "Alex Silva", current_team="Team B"),
    ])

    result = mapper.resolve("Alex Silva")

    assert result.matched is False
    assert result.ambiguous is True
    assert result.confidence_level == CONFIDENCE_AMBIGUOUS
    assert result.safe_for_player_elo_update is False


def test_low_confidence_fuzzy_match_is_unmatched() -> None:
    mapper = PlayerMapper([
        CanonicalPlayerRecord("p_1", "Alexander Silva"),
    ])

    result = mapper.resolve("Completely Different")

    assert result.matched is False
    assert result.confidence_level == CONFIDENCE_UNMATCHED
    assert result.safe_for_player_elo_update is False
