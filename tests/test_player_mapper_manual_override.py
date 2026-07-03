from src.entity_resolution.player_mapper import (
    CONFIDENCE_HIGH,
    CanonicalPlayerRecord,
    PlayerMapper,
)


def test_manual_override_is_auditable_and_high_confidence() -> None:
    mapper = PlayerMapper(
        canonical_players=[
            CanonicalPlayerRecord("p_manual", "Verified Player", current_team="Team A"),
        ],
        aliases_config={
            "manual_overrides": [
                {
                    "alias": "V. Player",
                    "canonical_player_id": "p_manual",
                    "team": "Team A",
                    "season": "2024",
                    "reason": "Manual verification in local CSV.",
                }
            ],
            "aliases": [],
        },
    )

    result = mapper.resolve("V. Player", team="Team A", season="2024")

    assert result.matched is True
    assert result.canonical_player_id == "p_manual"
    assert result.confidence_level == CONFIDENCE_HIGH
    assert result.method == "manual_override"
    assert result.audit["auditable"] is True
    assert result.safe_for_player_elo_update is True
