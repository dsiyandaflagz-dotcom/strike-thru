from src.events.provider_harmonizer import harmonize_event, harmonize_events


def test_statsbomb_harmonizer_preserves_raw_fields_and_provider_ids() -> None:
    raw = {
        "id": "evt_1",
        "match_id": "match_1",
        "type": {"name": "Pass"},
        "team": {"id": 10, "name": "Team A"},
        "player": {"id": 99, "name": "Player One"},
        "location": [30, 20],
        "minute": 12,
        "second": 5,
        "pass": {"outcome": {"name": "Complete"}},
        "custom_provider_field": {"nested": True},
    }

    event = harmonize_event(raw, provider="statsbomb", known_teams=["Team A"])

    assert event.provider == "statsbomb"
    assert event.provider_event_id == "evt_1"
    assert event.provider_match_id == "match_1"
    assert event.raw_event_type == "Pass"
    assert event.event_type == "pass"
    assert event.outcome == "successful"
    assert event.team_id == "10"
    assert event.player_id == "99"
    assert event.raw_event == raw
    assert event.raw_provider_fields["custom_provider_field"] == {"nested": True}
    assert event.original_x == 30
    assert event.original_y == 20


def test_harmonize_events_returns_dataframe_with_raw_json() -> None:
    rows = harmonize_events(
        [
            {
                "eventId": 1,
                "matchId": 2,
                "eventName": "pass",
                "team_name": "Team B",
                "player_name": "Player Two",
                "x": 50,
                "y": 50,
                "outcome": "successful",
            }
        ],
        provider="wyscout",
    )

    assert len(rows) == 1
    assert rows.loc[0, "event_type"] == "pass"
    assert "raw_event_json" in rows.columns
    assert '"eventId": 1' in rows.loc[0, "raw_event_json"]
