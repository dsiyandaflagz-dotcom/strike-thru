from src.entity_resolution.player_mapper import (
    CONFIDENCE_AMBIGUOUS,
    CONFIDENCE_HIGH,
    CONFIDENCE_UNMATCHED,
    CanonicalPlayerRecord,
    PlayerMapper,
)


def test_player_mapper_skeleton_imports_and_keeps_provider_ids_empty() -> None:
    record = CanonicalPlayerRecord("p_1", "Sample Player")

    assert record.provider_ids == {
        "statsbomb": None,
        "wyscout": None,
        "local": None,
        "news": None,
    }
    assert record.confidence_notes == ""


def test_player_mapper_supports_manual_aliases_without_provider_claims() -> None:
    mapper = PlayerMapper(
        canonical_players=[CanonicalPlayerRecord("p_1", "Verified Player", current_team="Team A")],
        aliases_config={
            "aliases": [
                {
                    "alias": "V Player",
                    "canonical_player_id": "p_1",
                    "team": "Team A",
                    "season": "2024",
                    "reason": "Manual local alias.",
                }
            ],
            "manual_overrides": [],
        },
    )

    result = mapper.resolve("V Player", team="Team A", season="2024")

    assert result.matched is True
    assert result.canonical_player_id == "p_1"
    assert result.method == "manual_alias"
    assert result.confidence_level == CONFIDENCE_HIGH
    assert result.audit["auditable"] is True


def test_ambiguous_player_disables_player_elo_update() -> None:
    mapper = PlayerMapper([
        CanonicalPlayerRecord("p_1", "Chris Lee", current_team="Team A"),
        CanonicalPlayerRecord("p_2", "Chris Lee", current_team="Team B"),
    ])

    result = mapper.resolve("Chris Lee")

    assert result.matched is False
    assert result.ambiguous is True
    assert result.confidence_level == CONFIDENCE_AMBIGUOUS
    assert result.safe_for_player_elo_update is False


def test_unmatched_player_is_not_safe_for_player_elo_update() -> None:
    mapper = PlayerMapper([])

    result = mapper.resolve("Unknown Player")

    assert result.matched is False
    assert result.confidence_level == CONFIDENCE_UNMATCHED
    assert result.safe_for_player_elo_update is False

