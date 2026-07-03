from src.features.team_context_snapshot import build_team_context_snapshot


def test_team_context_snapshot_records_missing_data_warnings() -> None:
    snapshot = build_team_context_snapshot("A", "2026-07-02", manager=None, finance=0.5)
    assert snapshot.features["finance"] == 0.5
    assert snapshot.missing_data_warnings == ["manager missing; feature disabled."]

