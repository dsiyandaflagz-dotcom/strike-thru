from src.data.source_coverage_audit import make_coverage_record, save_coverage_records
from src.database.db import safe_read_table
from src.database.schema import create_schema
from src.evaluation.momentum_ablation import momentum_ablation_summary
from src.evo_dev.mistake_taxonomy import MistakeCode, classify_error_analysis, get_mistake_definition
from src.features.event_window_features import build_event_window_features, events_available_for_pre_match
from src.features.game_state import build_game_state_features
from src.features.live_state_memory import LiveStateMemory
from src.features.momentum_engine import build_live_momentum_features, build_pre_match_momentum_summaries
from src.ingestion.event_data_ingestor import ingest_event_data


def _coverage():
    return [
        make_coverage_record("statsbomb_open_data", "events", available=True),
        make_coverage_record("statsbomb_open_data", "passes", available=True),
        make_coverage_record("statsbomb_open_data", "shots", available=True),
    ]


def _event(event_id: str, event_type: str, minute: float, team_id: int = 1, *, x=30, y=40, end_x=None, end_y=None, outcome="Complete", xg=None):
    raw = {
        "id": event_id,
        "match_id": "provider_match_1",
        "type": {"name": event_type},
        "team": {"id": team_id, "name": f"Team {team_id}"},
        "player": {"id": f"p{team_id}", "name": f"Player {team_id}"},
        "minute": minute,
        "second": 0,
    }
    if x is not None and y is not None:
        raw["location"] = [x, y]
    if event_type == "Pass":
        raw["pass"] = {"outcome": {"name": outcome}}
        if end_x is not None and end_y is not None:
            raw["pass"]["end_location"] = [end_x, end_y]
    if event_type == "Shot":
        raw["shot"] = {"outcome": {"name": outcome}}
        if xg is not None:
            raw["shot"]["statsbomb_xg"] = xg
    if event_type == "Bad Behaviour":
        raw["outcome"] = outcome
    return raw


def _seed_events(db_path, events):
    create_schema(db_path)
    coverage = _coverage()
    save_coverage_records(db_path, coverage)
    return ingest_event_data(
        events,
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=[record.to_dict() for record in coverage],
    )


def test_live_features_use_only_events_up_to_current_minute(tmp_path) -> None:
    db_path = tmp_path / "live.sqlite3"
    _seed_events(db_path, [
        _event("p1", "Pass", 5, end_x=90, end_y=40),
        _event("s1", "Shot", 8, outcome="Saved", xg=0.2),
        _event("s2", "Shot", 20, outcome="Goal", xg=0.7),
    ])

    momentum = build_live_momentum_features(db_path, match_id=1, current_minute=10, report_path=tmp_path / "live_momentum_safety_report.md")

    assert not momentum.empty
    assert momentum["max_event_minute_used"].max() <= 10
    assert int(momentum["future_events_excluded"].iloc[0]) == 1
    assert len(safe_read_table(db_path, "live_momentum_snapshots")) >= 1
    assert (tmp_path / "live_momentum_safety_report.md").exists()


def test_pre_match_features_cannot_use_same_match_events(tmp_path) -> None:
    assert events_available_for_pre_match(
        event_match_id=1,
        target_match_id=1,
        event_match_date="2020-01-01",
        target_match_date="2020-01-01",
    ) is False
    assert events_available_for_pre_match(
        event_match_id=1,
        target_match_id=2,
        event_match_date="2020-01-01",
        target_match_date="2020-01-02",
    ) is True


def test_pre_match_momentum_uses_only_previous_matches(tmp_path) -> None:
    db_path = tmp_path / "prematch.sqlite3"
    _seed_events(db_path, [_event("p1", "Pass", 5, end_x=90, end_y=40)])
    with __import__("src.database.db", fromlist=["get_connection"]).get_connection(db_path) as conn:
        conn.executemany(
            "INSERT INTO teams (team_id, team_key, display_name, created_at) VALUES (?, ?, ?, ?)",
            [
                (1, "a", "A", "2020-01-01T00:00:00"),
                (2, "b", "B", "2020-01-01T00:00:00"),
                (3, "c", "C", "2020-01-01T00:00:00"),
            ],
        )
        conn.execute(
            """
            INSERT INTO matches (match_id, date, home_team_id, away_team_id, home_team, away_team, home_score, away_score, competition, country, neutral, created_at)
            VALUES (1, '2020-01-01', 1, 2, 'A', 'B', 1, 0, 'league', 'X', 0, '2020-01-01T00:00:00')
            """
        )
        conn.execute(
            """
            INSERT INTO matches (match_id, date, home_team_id, away_team_id, home_team, away_team, home_score, away_score, competition, country, neutral, created_at)
            VALUES (2, '2020-01-02', 1, 3, 'A', 'C', 0, 0, 'league', 'X', 0, '2020-01-01T00:00:00')
            """
        )
        conn.commit()

    same_match = build_pre_match_momentum_summaries(db_path, target_match_id=1, target_match_date="2020-01-01")
    next_match = build_pre_match_momentum_summaries(db_path, target_match_id=2, target_match_date="2020-01-02")

    assert bool(same_match.iloc[0]["feature_disabled"]) is True
    assert next_match.loc[0, "source_match_id"] == 1


def test_momentum_disabled_when_event_data_missing(tmp_path) -> None:
    db_path = tmp_path / "missing.sqlite3"
    create_schema(db_path)

    momentum = build_live_momentum_features(db_path, match_id=1, current_minute=10, report_path=tmp_path / "live_momentum_safety_report.md")

    assert bool(momentum.loc[0, "feature_disabled"]) is True
    assert "disabled" in momentum.loc[0, "missing_data_warning"]


def test_event_count_fallback_works_with_low_confidence_when_coordinates_missing(tmp_path) -> None:
    db_path = tmp_path / "event_count.sqlite3"
    _seed_events(db_path, [
        _event("p1", "Pass", 5, x=None, y=None),
        _event("d1", "Duel", 6, x=None, y=None),
    ])

    features = build_event_window_features(db_path, match_id=1, current_minute=10)

    assert features.loc[0, "event_count_last_10_min"] == 2
    assert features.loc[0, "coordinate_coverage"] == 0.0
    assert features.loc[0, "confidence_label"] == "low"
    assert "event-count fallback" in features.loc[0, "missing_data_warning"]


def test_coordinate_based_game_state_and_momentum_require_coordinates(tmp_path) -> None:
    db_path = tmp_path / "coordinates.sqlite3"
    _seed_events(db_path, [
        _event("p1", "Pass", 5, end_x=90, end_y=40),
        _event("p2", "Pass", 7, team_id=2, x=95, y=40, end_x=100, end_y=42),
    ])

    game_state = build_game_state_features(db_path, match_id=1, current_minute=10, report_path=tmp_path / "game_state_feature_coverage.csv")
    momentum = build_live_momentum_features(db_path, match_id=1, current_minute=10, report_path=tmp_path / "live_momentum_safety_report.md")

    assert game_state.loc[0, "territory_pressure"] > 0
    assert game_state.loc[0, "confidence_label"] == "medium"
    assert momentum["territory_swing_score"].max() > 0
    assert (tmp_path / "game_state_feature_coverage.csv").exists()


def test_live_state_memory_rejects_future_events() -> None:
    memory = LiveStateMemory(match_id=1)
    memory.advance_to(20)

    assert memory.add_event({"match_id": 1, "minute": 10, "event_type": "pass"}) is True
    assert memory.add_event({"match_id": 1, "minute": 25, "event_type": "shot"}) is False
    assert len(memory.snapshot()["events"]) == 1


def test_momentum_ablation_report(tmp_path) -> None:
    result = momentum_ablation_summary(0.75, 0.73, report_path=tmp_path / "momentum_ablation.md")

    assert result["momentum_features_help"] is True
    assert result["recommendation"] == "candidate_for_validation"
    assert (tmp_path / "momentum_ablation.md").exists()


def test_momentum_mistake_codes_are_registered_and_classified() -> None:
    assert get_mistake_definition(MistakeCode.MOMENTUM_OVERFIT).allowed_actions
    assert get_mistake_definition(MistakeCode.LIVE_EVENT_LEAKAGE_RISK).kill_candidate is True

    codes = classify_error_analysis({
        "warnings": ["live event leakage risk"],
        "event_coverage": {"low_coverage_rows": 2},
        "game_state": {"missing_features": 1},
        "momentum_overfit": True,
    })

    assert MistakeCode.LIVE_EVENT_LEAKAGE_RISK in codes
    assert MistakeCode.EVENT_COVERAGE_TOO_LOW in codes
    assert MistakeCode.GAME_STATE_FEATURE_MISSING in codes
    assert MistakeCode.MOMENTUM_OVERFIT in codes
