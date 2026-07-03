from src.features.context_metadata import context_from_row


def test_context_metadata_extracts_fields() -> None:
    context = context_from_row({"continent": "Europe", "competition": "League", "neutral": 1})
    assert context.continent == "Europe"
    assert context.league == "League"
    assert context.neutral_venue is True

