from pathlib import Path
import sqlite3
import subprocess
import sys

from src.database.schema import SCHEMA_VERSION, create_schema
from src.database.db import (
    list_tables,
    read_table,
    safe_read_table,
    table_exists,
    upsert_dataframe,
)
import pandas as pd


CANONICAL_PROMPT_2_TABLES = {
    "teams",
    "competitions",
    "matches",
    "managers",
    "players",
    "aliases",
    "team_elo_history",
    "current_team_elo",
    "rolling_form_features",
    "manager_team_history",
    "manager_change_events",
    "manager_change_features",
    "feature_rows",
    "predictions",
    "walk_forward_predictions",
    "walk_forward_state_snapshots",
    "walk_forward_error_history",
    "model_registry",
    "model_evaluations",
    "validation_splits",
    "promotion_holdout_usage",
    "locked_test_reports",
    "audit_events",
    "evo_dev_genomes",
    "evo_dev_runs",
    "evo_dev_candidate_results",
    "evo_dev_archives",
    "evo_dev_niche_elites",
    "evo_dev_mistake_taxonomy",
    "evo_dev_operator_history",
    "events",
    "lineups",
    "substitutions",
    "player_match_values",
    "player_elo_history",
    "current_player_elo",
    "momentum_features",
    "positioning_features",
    "player_chemistry_features",
    "coach_strategy_features",
    "news_articles",
    "news_evidence_items",
    "news_context_features",
    "credit_reports",
}


def test_create_schema_creates_tables(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)

    required_tables = [
        "teams",
        "competitions",
        "matches",
        "ratings_history",
        "current_ratings",
        "team_form_features",
        "feature_rows",
        "predictions",
        "model_evaluations",
        "managers",
        "manager_team_history",
        "manager_change_events",
        "manager_change_features",
        "walk_forward_predictions",
        "walk_forward_state_snapshots",
        "walk_forward_error_history",
        "players",
        "player_aliases",
        "player_match_stats",
        "player_ratings",
        "player_rating_history",
        "player_match_values",
        "player_action_values",
        "line_breaking_passes",
        "defensive_action_values",
        "offensive_action_values",
        "events",
        "event_actions",
        "spadl_actions",
        "lineups",
        "substitutions",
        "match_momentum_features",
        "historical_momentum_features",
        "live_momentum_snapshots",
        "player_positioning_features",
        "team_shape_features",
        "attacking_structure_features",
        "defensive_structure_features",
        "positioning_matchup_features",
        "model_registry",
        "retraining_runs",
        "prediction_outcomes",
        "drift_reports",
        "ablation_results",
        "validation_splits",
        "locked_test_reports",
        "evo_devo_genomes",
        "evo_devo_runs",
        "evo_devo_candidate_results",
        "system_genome_registry",
        "coaches",
        "squads",
        "team_match_stats",
        "coach_team_history",
        "coach_strategy_profiles",
        "team_strategy_profiles",
        "player_form_features",
        "lineup_chemistry_features",
        "substitution_features",
        "news_articles",
        "news_context_features",
        "news_evidence_items",
        "credit_reports",
    ]

    for table in required_tables:
        df = read_table(db_path, table)
        assert df is not None

    created_tables = set(list_tables(db_path))
    assert CANONICAL_PROMPT_2_TABLES.issubset(created_tables)
    assert "schema_migrations" in created_tables

    matches_columns = set(read_table(db_path, "matches").columns)
    assert {
        "match_id",
        "date",
        "home_team_id",
        "away_team_id",
        "home_team",
        "away_team",
        "home_score",
        "away_score",
        "competition",
        "country",
        "neutral",
        "home_manager",
        "away_manager",
    }.issubset(matches_columns)
    assert table_exists(db_path, "matches")
    assert safe_read_table(db_path, "missing_table").empty

    migrations = read_table(db_path, "schema_migrations")
    assert SCHEMA_VERSION in set(migrations["version"])

    form_columns = set(read_table(db_path, "team_form_features").columns)
    assert {
        "last_5_points_per_game",
        "last_10_points_per_game",
        "last_5_goals_for",
        "last_5_goals_against",
        "clean_sheet_rate_last_5",
        "failed_to_score_rate_last_10",
        "recent_form_score",
    }.issubset(form_columns)

    feature_columns = set(read_table(db_path, "feature_rows").columns)
    assert {
        "match_id",
        "result_label",
        "home_pre_match_elo",
        "away_pre_match_elo",
        "home_last_5_points_per_game",
        "away_last_5_points_per_game",
        "data_coverage_score",
    }.issubset(feature_columns)

    walk_forward_columns = set(read_table(db_path, "walk_forward_predictions").columns)
    assert {
        "state_snapshot_id",
        "prediction_order",
        "predicted_at",
        "result_revealed",
    }.issubset(walk_forward_columns)


def test_schema_cli_creates_database(tmp_path: Path) -> None:
    db_path = tmp_path / "cli_created.sqlite3"
    result = subprocess.run(
        [sys.executable, "-m", "src.database.schema", str(db_path)],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        capture_output=True,
        text=True,
    )

    assert db_path.exists()
    assert "Created schema" in result.stdout
    assert table_exists(db_path, "teams")


def test_upsert_dataframe_updates_existing_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    create_schema(db_path)
    first = pd.DataFrame([{
        "team_key": "team_a",
        "display_name": "Team A",
        "created_at": "2024-01-01T00:00:00Z",
    }])
    second = pd.DataFrame([{
        "team_key": "team_a",
        "display_name": "Team Alpha",
        "created_at": "2024-01-02T00:00:00Z",
    }])

    upsert_dataframe(db_path, "teams", first, ["team_key"])
    upsert_dataframe(db_path, "teams", second, ["team_key"])
    teams = read_table(db_path, "teams")

    assert len(teams) == 1
    assert teams.iloc[0]["display_name"] == "Team Alpha"


def test_schema_backs_up_incompatible_tables_instead_of_dropping(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE feature_rows (legacy_value TEXT)")
        conn.execute("INSERT INTO feature_rows (legacy_value) VALUES ('keep-me')")
        conn.commit()

    create_schema(db_path)

    tables = list_tables(db_path)
    backup_tables = [name for name in tables if name.startswith("feature_rows_backup_")]
    assert backup_tables
    backup_df = read_table(db_path, backup_tables[0])
    assert backup_df.iloc[0]["legacy_value"] == "keep-me"

    feature_columns = set(read_table(db_path, "feature_rows").columns)
    assert "match_id" in feature_columns

    audit_events = read_table(db_path, "audit_events")
    assert "schema_table_backup" in set(audit_events["event_type"])
