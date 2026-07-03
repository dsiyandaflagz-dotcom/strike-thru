from src.features.international_squad_context import build_squad_snapshot, squad_features


def test_international_squad_context_does_not_invent_players() -> None:
    snapshot = build_squad_snapshot("Country A", "2026-07-02")
    features = squad_features(snapshot)
    assert features["player_level_squad_features_enabled"] is False
    assert "missing" in features["warning"].lower()

