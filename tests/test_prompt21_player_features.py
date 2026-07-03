import pandas as pd

from src.data.source_coverage_audit import make_coverage_record, save_coverage_records
from src.database.db import safe_read_table
from src.database.schema import create_schema
from src.evaluation.player_feature_ablation import player_feature_ablation_summary
from src.evo_dev.mistake_taxonomy import MistakeCode, get_mistake_definition
from src.features.line_breaking_passes import build_line_breaking_pass_features
from src.features.passing_features import build_passing_features
from src.features.player_elo import build_player_elo_history
from src.features.player_value import build_player_value_features
from src.ingestion.event_data_ingestor import ingest_event_data
from src.ingestion.positional_snapshot_ingestor import ingest_positional_snapshots


def _matches() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "match_id": 1,
            "date": "2020-01-01",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_score": 2,
            "away_score": 0,
        },
        {
            "match_id": 2,
            "date": "2020-01-08",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_score": 0,
            "away_score": 1,
        },
    ])


def _participation(minutes: float = 90.0) -> pd.DataFrame:
    return pd.DataFrame([
        {"match_id": 1, "player_id": "p1", "team_id": 1, "minutes": minutes, "mapping_confidence": "high"},
        {"match_id": 1, "player_id": "p2", "team_id": 2, "minutes": minutes, "mapping_confidence": "high"},
        {"match_id": 2, "player_id": "p1", "team_id": 1, "minutes": minutes, "mapping_confidence": "high"},
        {"match_id": 2, "player_id": "p2", "team_id": 2, "minutes": minutes, "mapping_confidence": "high"},
    ])


def _coverage_records():
    return [
        make_coverage_record("statsbomb_open_data", "events", available=True),
        make_coverage_record("statsbomb_open_data", "passes", available=True),
        make_coverage_record("metrica_sample_tracking_data", "tracking", available=True),
    ]


def _pass_event() -> dict:
    return {
        "id": "pass_1",
        "match_id": "provider_match_1",
        "type": {"name": "Pass"},
        "team": {"id": 1, "name": "Team A"},
        "player": {"id": "p1", "name": "Player One"},
        "location": [30, 40],
        "minute": 10,
        "pass": {"outcome": {"name": "Complete"}, "end_location": [90, 40]},
    }


def test_player_elo_updates_only_after_match_result_is_revealed() -> None:
    unrevealed = build_player_elo_history(_matches(), _participation(), result_revealed=False)
    revealed = build_player_elo_history(_matches(), _participation(), result_revealed=True)

    assert unrevealed["elo_change"].abs().sum() == 0
    assert (unrevealed["player_elo_pre_match"] == unrevealed["post_match_elo"]).all()
    p1_match_1 = revealed[(revealed["player_id"] == "p1") & (revealed["match_id"] == 1)].iloc[0]
    p1_match_2 = revealed[(revealed["player_id"] == "p1") & (revealed["match_id"] == 2)].iloc[0]
    assert p1_match_1["player_elo_pre_match"] == 1500.0
    assert p1_match_2["player_elo_pre_match"] == p1_match_1["post_match_elo"]
    assert p1_match_2["player_elo_pre_match"] != 1500.0


def test_low_minute_players_get_low_player_elo_confidence() -> None:
    history = build_player_elo_history(_matches().iloc[:1], _participation(minutes=12.0).iloc[:2])

    assert set(history["player_elo_confidence"]) == {"low"}
    assert history["missing_data_warning"].str.contains("small sample").all()


def test_pass_features_require_event_level_pass_source(tmp_path) -> None:
    db_path = tmp_path / "missing_passes.sqlite3"
    create_schema(db_path)

    features = build_passing_features(db_path, report_path=tmp_path / "passing_feature_coverage.csv")

    assert bool(features.loc[0, "feature_disabled"]) is True
    assert "missing" in features.loc[0, "missing_data_warning"]
    assert (tmp_path / "passing_feature_coverage.csv").exists()


def test_missing_pass_data_disables_passing_features_even_with_coverage(tmp_path) -> None:
    db_path = tmp_path / "no_pass_events.sqlite3"
    create_schema(db_path)
    save_coverage_records(db_path, [make_coverage_record("statsbomb_open_data", "passes", available=True)])

    features = build_passing_features(db_path, report_path=tmp_path / "passing_feature_coverage.csv")

    assert bool(features.loc[0, "feature_disabled"]) is True
    assert "event-level pass events missing" in features.loc[0, "missing_data_warning"]


def test_proxy_line_breaking_is_lower_confidence_without_positioning(tmp_path) -> None:
    db_path = tmp_path / "line_breaking_proxy.sqlite3"
    create_schema(db_path)
    save_coverage_records(db_path, _coverage_records()[:2])
    ingest_event_data(
        [_pass_event()],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=[record.to_dict() for record in _coverage_records()[:2]],
    )

    features = build_line_breaking_pass_features(db_path, report_path=tmp_path / "line_breaking_pass_report.csv")

    assert features.loc[0, "confidence_label"] == "low_proxy"
    assert "proxy" in features.loc[0, "missing_data_warning"]


def test_high_confidence_line_breaking_requires_positioning_context(tmp_path) -> None:
    db_path = tmp_path / "line_breaking_high.sqlite3"
    create_schema(db_path)
    coverage = _coverage_records()
    save_coverage_records(db_path, coverage)
    ingest_event_data(
        [_pass_event()],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=[record.to_dict() for record in coverage],
    )
    ingest_positional_snapshots(
        [{"player_id": "statsbomb_open_data:p1", "team_id": 1, "x": 50, "y": 40, "ball_x": 52, "ball_y": 41}],
        source_id="metrica_sample_tracking_data",
        db_path=db_path,
        match_id=1,
        coverage_records=[record.to_dict() for record in coverage],
    )

    features = build_line_breaking_pass_features(db_path, report_path=tmp_path / "line_breaking_pass_report.csv")

    assert features.loc[0, "confidence_label"] == "high"
    assert features.loc[0, "player_line_breaking_pass_rate"] == 1.0
    assert len(safe_read_table(db_path, "line_breaking_passes")) == 1


def test_player_value_uses_available_evidence_and_reports_low_confidence(tmp_path) -> None:
    db_path = tmp_path / "player_value.sqlite3"
    create_schema(db_path)
    save_coverage_records(db_path, _coverage_records()[:2])
    ingest_event_data(
        [_pass_event()],
        source_id="statsbomb_open_data",
        db_path=db_path,
        match_id=1,
        coverage_records=[record.to_dict() for record in _coverage_records()[:2]],
    )

    values = build_player_value_features(db_path, report_path=tmp_path / "player_value_report.csv")

    assert "player_value_proxy_score" in values.columns
    assert values.loc[0, "confidence_label"] == "low"
    assert (tmp_path / "player_value_report.csv").exists()
    assert len(safe_read_table(db_path, "player_match_values")) == 1


def test_player_feature_ablation_reports_whether_features_help(tmp_path) -> None:
    report_path = tmp_path / "player_feature_ablation.md"

    result = player_feature_ablation_summary(0.72, 0.70, report_path=report_path)

    assert result["player_features_help"] is True
    assert result["recommendation"] == "candidate_for_validation"
    assert report_path.exists()


def test_player_feature_mistake_codes_are_registered() -> None:
    assert get_mistake_definition(MistakeCode.PLAYER_ELO_SMALL_SAMPLE).allowed_actions
    assert get_mistake_definition("PASSING_DATA_MISSING_BUT_USED").allowed_mutation_targets == ("feature_group_switches",)
    assert get_mistake_definition(MistakeCode.LINE_BREAKING_PROXY_OVERWEIGHTED).kill_candidate is False

