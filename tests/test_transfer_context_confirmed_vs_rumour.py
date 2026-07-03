from src.features.transfer_context import transfer_event_confidence


def test_transfer_context_confirmed_vs_rumour() -> None:
    assert transfer_event_confidence("official")["confidence_label"] == "high"
    rumour = transfer_event_confidence("rumour")
    assert rumour["confidence_label"] == "weak"
    assert rumour["is_rumour"] is True

