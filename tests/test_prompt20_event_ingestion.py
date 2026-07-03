import json

from src.data.source_coverage_audit import make_coverage_record, save_coverage_records
from src.database.db import safe_read_table
from src.database.schema import create_schema
from src.ingestion.event_data_ingestor import event_data_available_for_pre_match_feature, ingest_event_data
from src.ingestion.event_ingestion_report import generate_event_ingestion_report
from src.ingestion.lineup_ingestor import ingest_lineups
from src.ingestion.pass_event_ingestor import ingest_aggregate_passing_stats, ingest_pass_events
from src.ingestion.player_mapper import ProviderBackedPlayerMapper
from src.ingestion.positional_snapshot_ingestor import ingest_positional_snapshots, positional_data_availability
from src.ingestion.shot_event_ingestor import ingest_shot_events
from src.ingestion.substitution_ingestor import ingest_substitutions


def _coverage(source_id: str, data_type: str = "events") -> list[dict]:
    return [make_coverage_record(source_id, data_type, available=True).to_dict()]


def _statsbomb_pass() -> dict:
    return {
        "id": "evt_pass_1",
        "match_id": "provider_match_1",
        "type": {"name": "Pass"},
        "team": {"id": 10, "name": "Team A"},
        "player": {"id": 99, "name": "Player One"},
        "location": [30, 20],
        "minute": 12,
        "second": 5,
        "pass": {"outcome": {"name": "Complete"}, "end_location": [60, 40]},
    }


def test_event_ingestion_through_source_adapter_preserves_raw_records(tmp_path) -> None:
    db_path = tmp_path / "events.sqlite3"

    rows = ingest_event_data(
        [_statsbomb_pass()],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=_coverage("statsbomb_open_data", "events"),
    )

    assert rows.loc[0, "event_type"] == "pass"
    assert rows.loc[0, "provider_event_id"] == "evt_pass_1"
    assert rows.loc[0, "provenance_id"] == "passes_availability"
    assert rows.loc[0, "end_x"] == 60
    raw_rows = safe_read_table(db_path, "raw_event_records")
    assert len(raw_rows) == 1
    assert json.loads(raw_rows.loc[0, "raw_event_json"])["id"] == "evt_pass_1"


def test_provider_backed_player_mapper_refuses_ambiguous_name_merge(tmp_path) -> None:
    db_path = tmp_path / "players.sqlite3"
    mapper = ProviderBackedPlayerMapper(db_path)
    mapper.resolve(provider_name="statsbomb_open_data", provider_player_id="p1", player_name="Alex Kim", team="Team A")
    mapper.resolve(provider_name="statsbomb_open_data", provider_player_id="p2", player_name="Alex Kim", team="Team A")

    result = mapper.resolve(provider_name="statsbomb_open_data", player_name="Alex Kim", team="Team A")

    assert result.ambiguous is True
    assert result.canonical_player_id is None
    unresolved = safe_read_table(db_path, "unresolved_player_mappings")
    assert len(unresolved) == 1
    assert "Ambiguous" in unresolved.loc[0, "warning"]


def test_missing_player_mapping_creates_warning(tmp_path) -> None:
    db_path = tmp_path / "missing_player.sqlite3"
    mapper = ProviderBackedPlayerMapper(db_path)

    result = mapper.resolve(provider_name="statsbomb_open_data", player_name="Unknown Player", team="Team Z")

    assert result.resolved is False
    assert "Missing provider ID" in result.warning
    assert len(safe_read_table(db_path, "unresolved_player_mappings")) == 1


def test_pass_event_provenance_and_missing_recipient_warning(tmp_path) -> None:
    db_path = tmp_path / "passes.sqlite3"

    rows = ingest_pass_events(
        [_statsbomb_pass()],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=_coverage("statsbomb_open_data", "passes"),
    )

    assert rows.loc[0, "provenance_id"] == "passes_availability"
    assert "recipient missing" in rows.loc[0, "pass_recipient_warning"].lower()


def test_aggregate_passing_is_not_treated_as_raw_passes(tmp_path) -> None:
    db_path = tmp_path / "aggregate.sqlite3"

    rows = ingest_aggregate_passing_stats(
        [{"team_id": "t1", "passes_completed": 81, "passes_attempted": 100}],
        source_id="soccerdata",
        db_path=db_path,
        match_id=1,
    )

    assert set(rows["stat_name"]) == {"passes_completed", "passes_attempted"}
    assert safe_read_table(db_path, "normalized_events").empty
    assert len(safe_read_table(db_path, "aggregate_player_or_team_stats")) == 2


def test_shot_xg_missing_safe(tmp_path) -> None:
    db_path = tmp_path / "shots.sqlite3"
    shot = {
        "id": "shot_1",
        "match_id": "provider_match_1",
        "type": {"name": "Shot"},
        "team": {"id": 10, "name": "Team A"},
        "player": {"id": 99, "name": "Player One"},
        "location": [100, 40],
        "minute": 44,
        "shot": {"outcome": {"name": "Saved"}},
    }

    rows = ingest_shot_events(
        [shot],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=_coverage("statsbomb_open_data", "shots"),
    )

    assert rows.loc[0, "event_type"] == "shot"
    assert rows.loc[0, "source_xg"] is None
    assert "no xg invented" in rows.loc[0, "xg_warning"].lower()


def test_event_data_from_match_n_is_not_available_before_match_n() -> None:
    assert event_data_available_for_pre_match_feature(
        event_match_id=1,
        target_match_id=1,
        event_match_date="2020-01-01",
        target_match_date="2020-01-01",
    ) is False
    assert event_data_available_for_pre_match_feature(
        event_match_id=1,
        target_match_id=2,
        event_match_date="2020-01-01",
        target_match_date="2020-01-02",
    ) is True
    assert event_data_available_for_pre_match_feature(
        event_match_id=3,
        target_match_id=2,
        event_match_date="2020-01-03",
        target_match_date="2020-01-02",
    ) is False


def test_positional_tracking_availability_reported_correctly(tmp_path) -> None:
    db_path = tmp_path / "tracking.sqlite3"

    rows = ingest_positional_snapshots(
        [{"player_id": "p1", "team_id": "t1", "x": 50, "y": 40, "ball_x": 51, "ball_y": 39, "frame_time": 1.2}],
        source_id="metrica_sample_tracking_data",
        db_path=db_path,
        match_id=1,
        coverage_records=_coverage("metrica_sample_tracking_data", "tracking"),
    )

    assert rows.loc[0, "positional_confidence_label"] == "high"
    availability = positional_data_availability("statsbomb_open_data", "event_derived_average_position")
    assert availability["is_tracking"] is False
    assert availability["confidence_label"] == "low"


def test_lineups_and_substitutions_preserve_mapping_warnings(tmp_path) -> None:
    db_path = tmp_path / "lineups.sqlite3"

    lineup_rows = ingest_lineups(
        [{"player_name": "Bench Player", "team_name": "Team A", "lineup_role": "bench", "position": "MF"}],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=_coverage("statsbomb_open_data", "lineups"),
    )
    substitution_rows = ingest_substitutions(
        [{"player_on_name": "Bench Player", "player_off_name": "Starter", "team_name": "Team A", "minute": 60}],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=_coverage("statsbomb_open_data", "events"),
    )

    assert lineup_rows.loc[0, "confidence_label"] == "low"
    assert "Missing provider ID" in lineup_rows.loc[0, "warning"]
    assert substitution_rows.loc[0, "confidence_label"] == "low"
    assert len(safe_read_table(db_path, "event_lineups")) == 1
    assert len(safe_read_table(db_path, "event_substitutions")) == 1


def test_event_ingestion_reports_are_generated(tmp_path) -> None:
    db_path = tmp_path / "reports.sqlite3"
    create_schema(db_path)
    save_coverage_records(
        db_path,
        [
            make_coverage_record("statsbomb_open_data", "events", available=True),
            make_coverage_record("statsbomb_open_data", "passes", partial=True),
            make_coverage_record("metrica_sample_tracking_data", "tracking", partial=True),
        ],
    )

    summary = generate_event_ingestion_report(db_path, tmp_path / "reports")

    assert summary["normalized_events"] == 0
    assert (tmp_path / "reports" / "event_ingestion_report.md").exists()
    assert (tmp_path / "reports" / "player_mapping_report.csv").exists()
    assert (tmp_path / "reports" / "unresolved_player_mappings.csv").exists()
    assert (tmp_path / "reports" / "event_source_coverage.csv").exists()
    assert (tmp_path / "reports" / "passing_data_coverage.csv").exists()
    assert (tmp_path / "reports" / "positional_data_coverage.csv").exists()

