from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3


SCHEMA_VERSION = "2026.07.02.canonical_v1"

TABLES = {
    "schema_migrations": """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            schema_migration_id INTEGER PRIMARY KEY,
            version TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
    """,
    "teams": """
        CREATE TABLE IF NOT EXISTS teams (
            team_id INTEGER PRIMARY KEY,
            team_key TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """,
    "competitions": """
        CREATE TABLE IF NOT EXISTS competitions (
            competition_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            country TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(name, country)
        )
    """,
    "matches": """
        CREATE TABLE IF NOT EXISTS matches (
            match_id INTEGER PRIMARY KEY,
            date TEXT NOT NULL,
            home_team_id INTEGER NOT NULL,
            away_team_id INTEGER NOT NULL,
            home_team TEXT NOT NULL,
            away_team TEXT NOT NULL,
            home_score INTEGER NOT NULL,
            away_score INTEGER NOT NULL,
            competition TEXT NOT NULL,
            country TEXT NOT NULL,
            neutral INTEGER NOT NULL DEFAULT 0,
            season TEXT,
            round TEXT,
            city TEXT,
            stadium TEXT,
            home_coach TEXT,
            away_coach TEXT,
            home_manager TEXT,
            away_manager TEXT,
            competition_id INTEGER,
            created_at TEXT NOT NULL,
            UNIQUE(date, home_team_id, away_team_id, competition, country),
            FOREIGN KEY(home_team_id) REFERENCES teams(team_id),
            FOREIGN KEY(away_team_id) REFERENCES teams(team_id),
            FOREIGN KEY(competition_id) REFERENCES competitions(competition_id)
        )
    """,
    "aliases": """
        CREATE TABLE IF NOT EXISTS aliases (
            alias_id INTEGER PRIMARY KEY,
            entity_type TEXT NOT NULL,
            entity_id INTEGER,
            alias TEXT NOT NULL,
            source TEXT,
            confidence REAL,
            created_at TEXT NOT NULL
        )
    """,
    "ratings_history": """
        CREATE TABLE IF NOT EXISTS ratings_history (
            rating_id INTEGER PRIMARY KEY,
            match_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            team TEXT NOT NULL,
            opponent TEXT NOT NULL,
            is_home INTEGER NOT NULL,
            neutral INTEGER NOT NULL,
            pre_match_elo REAL NOT NULL,
            opponent_pre_match_elo REAL NOT NULL,
            elo_difference REAL NOT NULL,
            post_match_elo REAL NOT NULL,
            elo_change REAL NOT NULL,
            result REAL NOT NULL,
            competition TEXT NOT NULL,
            competition_weight REAL NOT NULL,
            goal_difference_multiplier REAL NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(match_id, team)
        )
    """,
    "team_elo_history": """
        CREATE TABLE IF NOT EXISTS team_elo_history (
            team_elo_history_id INTEGER PRIMARY KEY,
            match_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            team TEXT NOT NULL,
            opponent TEXT NOT NULL,
            is_home INTEGER NOT NULL,
            neutral INTEGER NOT NULL,
            pre_match_elo REAL NOT NULL,
            opponent_pre_match_elo REAL NOT NULL,
            elo_difference REAL NOT NULL,
            post_match_elo REAL NOT NULL,
            elo_change REAL NOT NULL,
            result REAL NOT NULL,
            competition TEXT NOT NULL,
            competition_weight REAL NOT NULL,
            goal_difference_multiplier REAL NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(match_id, team)
        )
    """,
    "team_form_features": """
        CREATE TABLE IF NOT EXISTS team_form_features (
            team_form_feature_id INTEGER PRIMARY KEY,
            match_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            team_id INTEGER,
            team TEXT NOT NULL,
            opponent TEXT NOT NULL,
            is_home INTEGER NOT NULL,
            neutral INTEGER NOT NULL,
            last_5_points_per_game REAL NOT NULL,
            last_10_points_per_game REAL NOT NULL,
            last_5_goals_for REAL NOT NULL,
            last_5_goals_against REAL NOT NULL,
            last_10_goals_for REAL NOT NULL,
            last_10_goals_against REAL NOT NULL,
            clean_sheet_rate_last_5 REAL NOT NULL,
            clean_sheet_rate_last_10 REAL NOT NULL,
            failed_to_score_rate_last_5 REAL NOT NULL,
            failed_to_score_rate_last_10 REAL NOT NULL,
            home_form_points_per_game REAL NOT NULL,
            away_form_points_per_game REAL NOT NULL,
            neutral_form_points_per_game REAL NOT NULL,
            recent_form_score REAL NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(match_id, team)
        )
    """,
    "rolling_form_features": """
        CREATE TABLE IF NOT EXISTS rolling_form_features (
            rolling_form_feature_id INTEGER PRIMARY KEY,
            match_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            team_id INTEGER,
            team TEXT NOT NULL,
            opponent TEXT NOT NULL,
            is_home INTEGER NOT NULL,
            neutral INTEGER NOT NULL,
            last_5_points_per_game REAL NOT NULL,
            last_10_points_per_game REAL NOT NULL,
            last_5_goals_for REAL NOT NULL,
            last_5_goals_against REAL NOT NULL,
            last_10_goals_for REAL NOT NULL,
            last_10_goals_against REAL NOT NULL,
            clean_sheet_rate_last_5 REAL NOT NULL,
            clean_sheet_rate_last_10 REAL NOT NULL,
            failed_to_score_rate_last_5 REAL NOT NULL,
            failed_to_score_rate_last_10 REAL NOT NULL,
            home_form_points_per_game REAL NOT NULL,
            away_form_points_per_game REAL NOT NULL,
            neutral_form_points_per_game REAL NOT NULL,
            recent_form_score REAL NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(match_id, team)
        )
    """,
    "feature_rows": """
        CREATE TABLE IF NOT EXISTS feature_rows (
            feature_row_id INTEGER PRIMARY KEY,
            match_id INTEGER NOT NULL UNIQUE,
            date TEXT NOT NULL,
            home_team TEXT NOT NULL,
            away_team TEXT NOT NULL,
            competition TEXT NOT NULL,
            country TEXT NOT NULL,
            neutral INTEGER NOT NULL,
            result_label INTEGER NOT NULL,
            home_win INTEGER NOT NULL,
            draw INTEGER NOT NULL,
            away_win INTEGER NOT NULL,
            home_score INTEGER NOT NULL,
            away_score INTEGER NOT NULL,
            home_pre_match_elo REAL NOT NULL,
            away_pre_match_elo REAL NOT NULL,
            elo_difference REAL NOT NULL,
            home_recent_elo_change REAL NOT NULL,
            away_recent_elo_change REAL NOT NULL,
            home_last_5_points_per_game REAL NOT NULL,
            away_last_5_points_per_game REAL NOT NULL,
            home_last_10_points_per_game REAL NOT NULL,
            away_last_10_points_per_game REAL NOT NULL,
            home_last_5_goals_for REAL NOT NULL,
            away_last_5_goals_for REAL NOT NULL,
            home_last_5_goals_against REAL NOT NULL,
            away_last_5_goals_against REAL NOT NULL,
            home_clean_sheet_rate_last_5 REAL NOT NULL,
            away_clean_sheet_rate_last_5 REAL NOT NULL,
            home_failed_to_score_rate_last_5 REAL NOT NULL,
            away_failed_to_score_rate_last_5 REAL NOT NULL,
            home_advantage_applies INTEGER NOT NULL,
            competition_weight REAL NOT NULL,
            encoded_competition INTEGER NOT NULL,
            encoded_country INTEGER NOT NULL,
            home_manager_change_days REAL NOT NULL,
            away_manager_change_days REAL NOT NULL,
            home_manager_change_matches REAL NOT NULL,
            away_manager_change_matches REAL NOT NULL,
            home_manager_change_known INTEGER NOT NULL,
            away_manager_change_known INTEGER NOT NULL,
            data_coverage_score REAL NOT NULL,
            missing_advanced_data_warning INTEGER NOT NULL,
            missing_data_warnings TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """,
    "predictions": """
        CREATE TABLE IF NOT EXISTS predictions (
            prediction_id INTEGER PRIMARY KEY,
            match_id INTEGER,
            home_win_prob REAL,
            draw_prob REAL,
            away_win_prob REAL,
            expected_home_goals REAL,
            expected_away_goals REAL,
            created_at TEXT
        )
    """,
    "model_evaluations": """
        CREATE TABLE IF NOT EXISTS model_evaluations (
            evaluation_id INTEGER PRIMARY KEY,
            model_name TEXT,
            metric_name TEXT,
            metric_value REAL,
            evaluated_at TEXT,
            notes TEXT
        )
    """,
    "current_ratings": "CREATE TABLE IF NOT EXISTS current_ratings (current_rating_id INTEGER PRIMARY KEY, team_id INTEGER, team TEXT UNIQUE, rating REAL, updated_at TEXT)",
    "current_team_elo": "CREATE TABLE IF NOT EXISTS current_team_elo (current_team_elo_id INTEGER PRIMARY KEY, team_id INTEGER, team TEXT UNIQUE, rating REAL, updated_at TEXT)",
    "managers": "CREATE TABLE IF NOT EXISTS managers (manager_id INTEGER PRIMARY KEY, manager_key TEXT UNIQUE, display_name TEXT, created_at TEXT)",
    "manager_team_history": "CREATE TABLE IF NOT EXISTS manager_team_history (manager_team_history_id INTEGER PRIMARY KEY, manager_id INTEGER, team_id INTEGER, start_date TEXT, end_date TEXT, source TEXT, created_at TEXT)",
    "manager_change_events": "CREATE TABLE IF NOT EXISTS manager_change_events (manager_change_event_id INTEGER PRIMARY KEY, team_id INTEGER, previous_manager_id INTEGER, new_manager_id INTEGER, change_date TEXT, source TEXT, created_at TEXT)",
    "manager_change_features": "CREATE TABLE IF NOT EXISTS manager_change_features (manager_change_feature_id INTEGER PRIMARY KEY, match_id INTEGER, date TEXT, team_id INTEGER, team TEXT, manager_id INTEGER, manager_name TEXT, feature_available_date TEXT, manager_changed_recently INTEGER, matches_since_manager_change INTEGER, days_since_manager_change INTEGER, manager_first_3_games_record_before_match REAL, manager_first_5_games_record_before_match REAL, manager_first_10_games_record_before_match REAL, manager_historical_points_per_game_before_match REAL, manager_historical_goal_difference_before_match REAL, team_form_before_manager_change REAL, team_form_since_manager_change_before_match REAL, manager_bounce_signal REAL, manager_settling_period_signal REAL, days_since_change INTEGER, matches_since_change INTEGER, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "walk_forward_predictions": "CREATE TABLE IF NOT EXISTS walk_forward_predictions (walk_forward_prediction_id INTEGER PRIMARY KEY, run_id TEXT, match_id INTEGER, state_snapshot_id INTEGER, prediction_order INTEGER, predicted_at TEXT, home_win_prob REAL, draw_prob REAL, away_win_prob REAL, expected_home_goals REAL, expected_away_goals REAL, result_revealed INTEGER DEFAULT 0, created_at TEXT)",
    "walk_forward_state_snapshots": "CREATE TABLE IF NOT EXISTS walk_forward_state_snapshots (walk_forward_state_snapshot_id INTEGER PRIMARY KEY, run_id TEXT, snapshot_date TEXT, state_json TEXT, created_at TEXT)",
    "walk_forward_error_history": "CREATE TABLE IF NOT EXISTS walk_forward_error_history (walk_forward_error_history_id INTEGER PRIMARY KEY, run_id TEXT, match_id INTEGER, metric_name TEXT, metric_value REAL, created_at TEXT)",
    "players": "CREATE TABLE IF NOT EXISTS players (player_id INTEGER PRIMARY KEY, name TEXT, team_id INTEGER, position TEXT, created_at TEXT)",
    "player_aliases": "CREATE TABLE IF NOT EXISTS player_aliases (player_alias_id INTEGER PRIMARY KEY, player_id INTEGER, alias TEXT, source TEXT, confidence REAL, created_at TEXT)",
    "player_ratings": "CREATE TABLE IF NOT EXISTS player_ratings (player_rating_id INTEGER PRIMARY KEY, player_id INTEGER, rating REAL, updated_at TEXT)",
    "player_rating_history": "CREATE TABLE IF NOT EXISTS player_rating_history (player_rating_history_id INTEGER PRIMARY KEY, player_id INTEGER, match_id INTEGER, pre_match_rating REAL, post_match_rating REAL, rating_change REAL, created_at TEXT)",
    "current_player_elo": "CREATE TABLE IF NOT EXISTS current_player_elo (current_player_elo_id INTEGER PRIMARY KEY, player_id INTEGER UNIQUE, rating REAL, mapping_confidence TEXT, updated_at TEXT)",
    "player_elo_history": "CREATE TABLE IF NOT EXISTS player_elo_history (player_elo_history_id INTEGER PRIMARY KEY, player_id INTEGER, match_id INTEGER, pre_match_elo REAL, post_match_elo REAL, elo_change REAL, mapping_confidence TEXT, missing_data_warning TEXT, created_at TEXT)",
    "player_match_values": "CREATE TABLE IF NOT EXISTS player_match_values (player_match_value_id INTEGER PRIMARY KEY, player_id INTEGER, match_id INTEGER, value REAL, missing_data_warning TEXT, created_at TEXT)",
    "player_action_values": "CREATE TABLE IF NOT EXISTS player_action_values (player_action_value_id INTEGER PRIMARY KEY, player_id INTEGER, match_id INTEGER, action_id INTEGER, value REAL, missing_data_warning TEXT, created_at TEXT)",
    "line_breaking_passes": "CREATE TABLE IF NOT EXISTS line_breaking_passes (line_breaking_pass_id INTEGER PRIMARY KEY, match_id INTEGER, player_id INTEGER, event_id INTEGER, value REAL, missing_data_warning TEXT, created_at TEXT)",
    "defensive_action_values": "CREATE TABLE IF NOT EXISTS defensive_action_values (defensive_action_value_id INTEGER PRIMARY KEY, match_id INTEGER, player_id INTEGER, event_id INTEGER, value REAL, missing_data_warning TEXT, created_at TEXT)",
    "offensive_action_values": "CREATE TABLE IF NOT EXISTS offensive_action_values (offensive_action_value_id INTEGER PRIMARY KEY, match_id INTEGER, player_id INTEGER, event_id INTEGER, value REAL, missing_data_warning TEXT, created_at TEXT)",
    "coaches": "CREATE TABLE IF NOT EXISTS coaches (coach_id INTEGER PRIMARY KEY, name TEXT, team_id INTEGER, created_at TEXT)",
    "squads": "CREATE TABLE IF NOT EXISTS squads (squad_id INTEGER PRIMARY KEY, team_id INTEGER, season TEXT, created_at TEXT)",
    "lineups": "CREATE TABLE IF NOT EXISTS lineups (lineup_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, created_at TEXT)",
    "substitutions": "CREATE TABLE IF NOT EXISTS substitutions (substitution_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, player_in_id INTEGER, player_out_id INTEGER, minute INTEGER, created_at TEXT)",
    "events": "CREATE TABLE IF NOT EXISTS events (event_id INTEGER PRIMARY KEY, match_id INTEGER, event_type TEXT, event_time TEXT, created_at TEXT)",
    "event_actions": "CREATE TABLE IF NOT EXISTS event_actions (event_action_id INTEGER PRIMARY KEY, event_id INTEGER, match_id INTEGER, action_type TEXT, player_id INTEGER, team_id INTEGER, minute REAL, created_at TEXT)",
    "spadl_actions": "CREATE TABLE IF NOT EXISTS spadl_actions (spadl_action_id INTEGER PRIMARY KEY, event_action_id INTEGER, match_id INTEGER, action_type TEXT, result TEXT, bodypart TEXT, start_x REAL, start_y REAL, end_x REAL, end_y REAL, created_at TEXT)",
    "match_momentum_features": "CREATE TABLE IF NOT EXISTS match_momentum_features (match_momentum_feature_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, momentum_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "momentum_features": "CREATE TABLE IF NOT EXISTS momentum_features (momentum_feature_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, feature_name TEXT, feature_value REAL, mode TEXT, missing_data_warning TEXT, created_at TEXT)",
    "historical_momentum_features": "CREATE TABLE IF NOT EXISTS historical_momentum_features (historical_momentum_feature_id INTEGER PRIMARY KEY, team_id INTEGER, match_id INTEGER, momentum_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "live_momentum_snapshots": "CREATE TABLE IF NOT EXISTS live_momentum_snapshots (live_momentum_snapshot_id INTEGER PRIMARY KEY, match_id INTEGER, minute REAL, team_id INTEGER, momentum_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "player_positioning_features": "CREATE TABLE IF NOT EXISTS player_positioning_features (player_positioning_feature_id INTEGER PRIMARY KEY, match_id INTEGER, player_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "positioning_features": "CREATE TABLE IF NOT EXISTS positioning_features (positioning_feature_id INTEGER PRIMARY KEY, match_id INTEGER, entity_type TEXT, entity_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "team_shape_features": "CREATE TABLE IF NOT EXISTS team_shape_features (team_shape_feature_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "attacking_structure_features": "CREATE TABLE IF NOT EXISTS attacking_structure_features (attacking_structure_feature_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "defensive_structure_features": "CREATE TABLE IF NOT EXISTS defensive_structure_features (defensive_structure_feature_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "positioning_matchup_features": "CREATE TABLE IF NOT EXISTS positioning_matchup_features (positioning_matchup_feature_id INTEGER PRIMARY KEY, match_id INTEGER, home_team_id INTEGER, away_team_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "model_registry": "CREATE TABLE IF NOT EXISTS model_registry (model_registry_id INTEGER PRIMARY KEY, model_name TEXT, model_version TEXT, genome_version TEXT, model_type TEXT, artifact_path TEXT, feature_schema_path TEXT, training_start TEXT, training_end TEXT, validation_start TEXT, validation_end TEXT, walk_forward_backtest_id TEXT, accuracy REAL, log_loss REAL, brier_score REAL, calibration_error REAL, draw_quality REAL, data_coverage REAL, promoted_to_champion INTEGER DEFAULT 0, status TEXT, created_at TEXT)",
    "retraining_runs": "CREATE TABLE IF NOT EXISTS retraining_runs (retraining_run_id INTEGER PRIMARY KEY, run_id TEXT UNIQUE, started_at TEXT, finished_at TEXT, status TEXT, report_path TEXT)",
    "prediction_outcomes": "CREATE TABLE IF NOT EXISTS prediction_outcomes (prediction_outcome_id INTEGER PRIMARY KEY, prediction_id INTEGER, match_id INTEGER, result_label INTEGER, evaluated_at TEXT)",
    "drift_reports": "CREATE TABLE IF NOT EXISTS drift_reports (drift_report_id INTEGER PRIMARY KEY, report_date TEXT, metric_name TEXT, metric_value REAL, report_path TEXT, created_at TEXT)",
    "ablation_results": "CREATE TABLE IF NOT EXISTS ablation_results (ablation_result_id INTEGER PRIMARY KEY, run_id TEXT, feature_group TEXT, metric_name TEXT, metric_value REAL, created_at TEXT)",
    "validation_splits": "CREATE TABLE IF NOT EXISTS validation_splits (validation_split_id INTEGER PRIMARY KEY, split_name TEXT, match_id INTEGER, date TEXT, split_order INTEGER, usage_policy TEXT, train_start TEXT, train_end TEXT, validation_start TEXT, validation_end TEXT, test_start TEXT, test_end TEXT, locked INTEGER, created_at TEXT)",
    "promotion_holdout_usage": "CREATE TABLE IF NOT EXISTS promotion_holdout_usage (promotion_holdout_usage_id INTEGER PRIMARY KEY, model_name TEXT, model_version TEXT, holdout_name TEXT, used_at TEXT, purpose TEXT, notes TEXT)",
    "locked_test_reports": "CREATE TABLE IF NOT EXISTS locked_test_reports (locked_test_report_id INTEGER PRIMARY KEY, report_name TEXT, report_path TEXT, evaluated_at TEXT, notes TEXT)",
    "audit_events": "CREATE TABLE IF NOT EXISTS audit_events (audit_event_id INTEGER PRIMARY KEY, event_type TEXT NOT NULL, entity_name TEXT, event_payload TEXT, created_at TEXT NOT NULL)",
    "evo_dev_genomes": "CREATE TABLE IF NOT EXISTS evo_dev_genomes (evo_dev_genome_id INTEGER PRIMARY KEY, genome_name TEXT, genome_json TEXT, protected_hubs_json TEXT, created_at TEXT)",
    "evo_dev_runs": "CREATE TABLE IF NOT EXISTS evo_dev_runs (evo_dev_run_id INTEGER PRIMARY KEY, run_id TEXT UNIQUE, genome_id INTEGER, started_at TEXT, finished_at TEXT, status TEXT, notes TEXT)",
    "evo_dev_candidate_results": "CREATE TABLE IF NOT EXISTS evo_dev_candidate_results (evo_dev_candidate_result_id INTEGER PRIMARY KEY, run_id TEXT, candidate_name TEXT, metric_name TEXT, metric_value REAL, accepted INTEGER, created_at TEXT)",
    "evo_dev_archives": "CREATE TABLE IF NOT EXISTS evo_dev_archives (evo_dev_archive_id INTEGER PRIMARY KEY, archive_name TEXT, archive_json TEXT, created_at TEXT)",
    "evo_dev_niche_elites": "CREATE TABLE IF NOT EXISTS evo_dev_niche_elites (evo_dev_niche_elite_id INTEGER PRIMARY KEY, archive_id INTEGER, niche_key TEXT, candidate_name TEXT, score REAL, candidate_json TEXT, created_at TEXT)",
    "evo_dev_mistake_taxonomy": "CREATE TABLE IF NOT EXISTS evo_dev_mistake_taxonomy (evo_dev_mistake_taxonomy_id INTEGER PRIMARY KEY, mistake_key TEXT UNIQUE, description TEXT, created_at TEXT)",
    "evo_dev_operator_history": "CREATE TABLE IF NOT EXISTS evo_dev_operator_history (evo_dev_operator_history_id INTEGER PRIMARY KEY, run_id TEXT, operator_name TEXT, protected_hub_mutation_attempted INTEGER DEFAULT 0, success INTEGER, notes TEXT, created_at TEXT)",
    "bo_evaluation_history": "CREATE TABLE IF NOT EXISTS bo_evaluation_history (bo_evaluation_history_id INTEGER PRIMARY KEY, candidate_id TEXT, genome_version TEXT, candidate_config_hash TEXT, predicted_score REAL, predicted_uncertainty REAL, acquisition_score REAL, selected_for_real_evaluation INTEGER DEFAULT 0, real_validation_score REAL, evaluation_budget_step INTEGER, generation INTEGER, timestamp TEXT, created_at TEXT)",
    "bo_activation_events": "CREATE TABLE IF NOT EXISTS bo_activation_events (bo_activation_event_id INTEGER PRIMARY KEY, optimizer_mode TEXT, activated INTEGER, reason TEXT, valid_evaluations INTEGER, generations_completed INTEGER, champion_stagnation_generations INTEGER, timestamp TEXT, created_at TEXT)",
    "optimizer_benchmark_runs": "CREATE TABLE IF NOT EXISTS optimizer_benchmark_runs (optimizer_benchmark_run_id INTEGER PRIMARY KEY, run_id TEXT UNIQUE, optimizer_mode TEXT, started_at TEXT, finished_at TEXT, status TEXT, notes TEXT)",
    "optimizer_benchmark_results": "CREATE TABLE IF NOT EXISTS optimizer_benchmark_results (optimizer_benchmark_result_id INTEGER PRIMARY KEY, run_id TEXT, optimizer_mode TEXT, candidate_id TEXT, metric_name TEXT, metric_value REAL, generation INTEGER, created_at TEXT)",
    "niche_bo_runs": "CREATE TABLE IF NOT EXISTS niche_bo_runs (niche_bo_run_id INTEGER PRIMARY KEY, run_id TEXT UNIQUE, niche_key TEXT, started_at TEXT, finished_at TEXT, status TEXT, notes TEXT)",
    "niche_bo_results": "CREATE TABLE IF NOT EXISTS niche_bo_results (niche_bo_result_id INTEGER PRIMARY KEY, run_id TEXT, niche_key TEXT, candidate_id TEXT, predicted_score REAL, predicted_uncertainty REAL, acquisition_score REAL, selected_for_real_evaluation INTEGER DEFAULT 0, real_validation_score REAL, evaluation_budget_step INTEGER, generation INTEGER, timestamp TEXT, created_at TEXT)",
    "evo_dev_resource_usage": "CREATE TABLE IF NOT EXISTS evo_dev_resource_usage (evo_dev_resource_usage_id INTEGER PRIMARY KEY, run_id TEXT, candidate_id TEXT, training_time_seconds REAL, candidate_cost REAL, improvement_per_cost REAL, decision TEXT, reason TEXT, created_at TEXT)",
    "evo_dev_candidate_audits": "CREATE TABLE IF NOT EXISTS evo_dev_candidate_audits (evo_dev_candidate_audit_id INTEGER PRIMARY KEY, run_id TEXT, candidate_id TEXT, genome_version TEXT, audit_json TEXT, created_at TEXT)",
    "evo_dev_reproducibility_records": "CREATE TABLE IF NOT EXISTS evo_dev_reproducibility_records (evo_dev_reproducibility_record_id INTEGER PRIMARY KEY, candidate_id TEXT, candidate_config_hash TEXT, reproducibility_json TEXT, created_at TEXT)",
    "source_registry": "CREATE TABLE IF NOT EXISTS source_registry (source_id TEXT PRIMARY KEY, source_name TEXT, adapter_name TEXT, source_type TEXT, data_layers_supported TEXT, coverage_notes TEXT, license_or_usage_notes TEXT, reliability_tier TEXT, requires_api_key INTEGER, is_free INTEGER, is_manual INTEGER, is_blocked INTEGER, blocked_reason TEXT, access_mode TEXT, auto_fetch_allowed INTEGER, manual_download_required INTEGER, api_key_env_var TEXT, rate_limit_policy TEXT, cache_ttl_hours INTEGER, source_url TEXT, terms_url TEXT, fetch_priority INTEGER, fetch_status TEXT, last_fetch_attempt_at TEXT, last_successful_fetch_at TEXT, failure_reason TEXT, forbidden_fields TEXT, allowed_data_layers TEXT, offline_cache_available INTEGER, raw_cache_path TEXT, last_verified_at TEXT)",
    "source_coverage_matrix": "CREATE TABLE IF NOT EXISTS source_coverage_matrix (coverage_id INTEGER PRIMARY KEY, source_id TEXT, data_type TEXT, team_id INTEGER, competition_id INTEGER, season TEXT, country TEXT, continent TEXT, confederation TEXT, date_start TEXT, date_end TEXT, coverage_status TEXT, match_count_available INTEGER, match_count_expected INTEGER, player_count_available INTEGER, event_count_available INTEGER, confidence_label TEXT, usable_for_training INTEGER, usable_for_prediction INTEGER, limitations TEXT, checked_at TEXT)",
    "feature_provenance": "CREATE TABLE IF NOT EXISTS feature_provenance (feature_name TEXT PRIMARY KEY, feature_group TEXT, raw_data_type TEXT, source_id TEXT, source_record_reference TEXT, is_raw INTEGER, is_derived INTEGER, derivation_description TEXT, as_of_date_rule TEXT, known_before_match_required INTEGER, coverage_required TEXT, confidence_label TEXT, leakage_risk_level TEXT, fallback_behavior TEXT, disabled_if_missing INTEGER)",
    "raw_source_files": "CREATE TABLE IF NOT EXISTS raw_source_files (raw_source_file_id INTEGER PRIMARY KEY, source_id TEXT, file_path TEXT, checksum TEXT, ingested_at TEXT, notes TEXT)",
    "source_ingestion_runs": "CREATE TABLE IF NOT EXISTS source_ingestion_runs (source_ingestion_run_id INTEGER PRIMARY KEY, source_id TEXT, started_at TEXT, finished_at TEXT, status TEXT, rows_ingested INTEGER, warnings TEXT)",
    "tracked_competitions": "CREATE TABLE IF NOT EXISTS tracked_competitions (tracked_competition_id INTEGER PRIMARY KEY, competition_key TEXT, display_name TEXT, country TEXT, continent TEXT, confederation TEXT, competition_type TEXT, season TEXT, enabled INTEGER, primary_source_id TEXT, fallback_source_ids TEXT, coverage_status TEXT, last_fixture_sync_at TEXT, last_result_sync_at TEXT, last_live_sync_at TEXT, created_at TEXT, updated_at TEXT, UNIQUE(competition_key, season))",
    "tracked_fixtures": "CREATE TABLE IF NOT EXISTS tracked_fixtures (fixture_tracking_id INTEGER PRIMARY KEY, match_id INTEGER, provider_match_id TEXT, source_id TEXT, competition_key TEXT, season TEXT, match_date TEXT, kickoff_time TEXT, kickoff_timezone TEXT, home_team_id INTEGER, away_team_id INTEGER, venue TEXT, round TEXT, stage TEXT, status TEXT, current_minute INTEGER, current_score_home INTEGER, current_score_away INTEGER, data_coverage_status TEXT, prediction_readiness_status TEXT, last_checked_at TEXT, last_live_update_at TEXT, final_confirmed_at TEXT, provenance_id TEXT, UNIQUE(source_id, provider_match_id))",
    "match_tracking_state": "CREATE TABLE IF NOT EXISTS match_tracking_state (match_id INTEGER PRIMARY KEY, tracking_status TEXT, lifecycle_phase TEXT, pre_match_prediction_id TEXT, latest_live_prediction_id TEXT, post_match_credit_report_id TEXT, last_successful_fetch_at TEXT, last_failed_fetch_at TEXT, failure_reason TEXT, stale_data_warning TEXT, missing_data_warnings_json TEXT, source_confidence_label TEXT, updated_at TEXT)",
    "live_match_snapshots": "CREATE TABLE IF NOT EXISTS live_match_snapshots (snapshot_id INTEGER PRIMARY KEY, match_id INTEGER, source_id TEXT, fetched_at TEXT, provider_timestamp TEXT, minute INTEGER, period TEXT, status TEXT, home_score INTEGER, away_score INTEGER, home_red_cards INTEGER, away_red_cards INTEGER, substitutions_count INTEGER, shots_home INTEGER, shots_away INTEGER, xg_home REAL, xg_away REAL, event_count INTEGER, raw_snapshot_path TEXT, provenance_id TEXT, confidence_label TEXT, latency_seconds REAL, is_stale INTEGER)",
    "live_prediction_updates": "CREATE TABLE IF NOT EXISTS live_prediction_updates (live_prediction_id INTEGER PRIMARY KEY, match_id INTEGER, snapshot_id INTEGER, prediction_time TEXT, minute INTEGER, home_win_probability REAL, draw_probability REAL, away_win_probability REAL, expected_goals_home REAL, expected_goals_away REAL, probability_shift_home REAL, probability_shift_draw REAL, probability_shift_away REAL, key_shift_reasons_json TEXT, disabled_feature_groups_json TEXT, data_coverage_warning TEXT, model_version TEXT, provenance_id TEXT)",
    "source_fetch_schedule": "CREATE TABLE IF NOT EXISTS source_fetch_schedule (schedule_id INTEGER PRIMARY KEY, source_id TEXT, competition_key TEXT, data_layer TEXT, interval_seconds INTEGER, enabled INTEGER, last_run_at TEXT, next_run_at TEXT, last_status TEXT, failure_count INTEGER, backoff_until TEXT, rate_limit_state_json TEXT)",
    "top5_tracking_runs": "CREATE TABLE IF NOT EXISTS top5_tracking_runs (run_id INTEGER PRIMARY KEY, run_type TEXT, started_at TEXT, finished_at TEXT, competitions_checked INTEGER, fixtures_checked INTEGER, live_matches_checked INTEGER, predictions_updated INTEGER, results_finalized INTEGER, errors_count INTEGER, warnings_count INTEGER, report_path TEXT)",
    "feature_availability_by_match": "CREATE TABLE IF NOT EXISTS feature_availability_by_match (feature_availability_by_match_id INTEGER PRIMARY KEY, match_id INTEGER, feature_group TEXT, coverage_status TEXT, confidence_label TEXT, warning TEXT, as_of_date TEXT, checked_at TEXT)",
    "feature_availability_by_team_season": "CREATE TABLE IF NOT EXISTS feature_availability_by_team_season (feature_availability_by_team_season_id INTEGER PRIMARY KEY, team_id INTEGER, season TEXT, feature_group TEXT, coverage_status TEXT, confidence_label TEXT, warning TEXT, checked_at TEXT)",
    "news_sources": "CREATE TABLE IF NOT EXISTS news_sources (news_source_id INTEGER PRIMARY KEY, source_name TEXT, source_tier TEXT, adapter_name TEXT, is_blocked INTEGER DEFAULT 0, notes TEXT, created_at TEXT)",
    "raw_team_news_items": "CREATE TABLE IF NOT EXISTS raw_team_news_items (raw_team_news_item_id INTEGER PRIMARY KEY, source_name TEXT, team TEXT, title TEXT, published_at TEXT, url TEXT, raw_text TEXT, created_at TEXT)",
    "structured_team_news_events": "CREATE TABLE IF NOT EXISTS structured_team_news_events (structured_team_news_event_id INTEGER PRIMARY KEY, team TEXT, event_type TEXT, confidence_label TEXT, source_tier TEXT, event_date TEXT, as_of_date TEXT, notes TEXT, created_at TEXT)",
    "manager_tenures": "CREATE TABLE IF NOT EXISTS manager_tenures (manager_tenure_id INTEGER PRIMARY KEY, team TEXT, manager_name TEXT, start_date TEXT, end_date TEXT, source TEXT, created_at TEXT)",
    "manager_performance_profiles": "CREATE TABLE IF NOT EXISTS manager_performance_profiles (manager_performance_profile_id INTEGER PRIMARY KEY, manager_name TEXT, matches_before_as_of INTEGER, points_per_game_before_as_of REAL, small_sample_warning TEXT, as_of_date TEXT, created_at TEXT)",
    "transfer_events": "CREATE TABLE IF NOT EXISTS transfer_events (transfer_event_id INTEGER PRIMARY KEY, team TEXT, player_name TEXT, direction TEXT, confirmation_status TEXT, confidence_label TEXT, event_date TEXT, source TEXT, created_at TEXT)",
    "transfer_windows": "CREATE TABLE IF NOT EXISTS transfer_windows (transfer_window_id INTEGER PRIMARY KEY, competition TEXT, country TEXT, window_name TEXT, start_date TEXT, end_date TEXT, created_at TEXT)",
    "squad_strength_snapshots": "CREATE TABLE IF NOT EXISTS squad_strength_snapshots (squad_strength_snapshot_id INTEGER PRIMARY KEY, team TEXT, snapshot_date TEXT, source TEXT, coverage_status TEXT, confidence_label TEXT, notes TEXT, created_at TEXT)",
    "financial_context_sources": "CREATE TABLE IF NOT EXISTS financial_context_sources (financial_context_source_id INTEGER PRIMARY KEY, source_name TEXT, source_tier TEXT, proxy_required INTEGER, notes TEXT, created_at TEXT)",
    "team_financial_proxy_snapshots": "CREATE TABLE IF NOT EXISTS team_financial_proxy_snapshots (team_financial_proxy_snapshot_id INTEGER PRIMARY KEY, team TEXT, snapshot_date TEXT, budget_score REAL, is_proxy INTEGER, source TEXT, confidence_label TEXT, created_at TEXT)",
    "team_context_feature_snapshots": "CREATE TABLE IF NOT EXISTS team_context_feature_snapshots (team_context_feature_snapshot_id INTEGER PRIMARY KEY, team TEXT, snapshot_date TEXT, feature_json TEXT, missing_data_warnings TEXT, created_at TEXT)",
    "news_to_match_feature_links": "CREATE TABLE IF NOT EXISTS news_to_match_feature_links (news_to_match_feature_link_id INTEGER PRIMARY KEY, match_id INTEGER, news_item_id INTEGER, feature_name TEXT, confidence_label TEXT, as_of_date TEXT, created_at TEXT)",
    "raw_event_records": "CREATE TABLE IF NOT EXISTS raw_event_records (raw_event_record_id INTEGER PRIMARY KEY, source_id TEXT, provider_match_id TEXT, provider_event_id TEXT, match_id INTEGER, raw_event_json TEXT, ingested_at TEXT)",
    "normalized_events": "CREATE TABLE IF NOT EXISTS normalized_events (normalized_event_id INTEGER PRIMARY KEY, source_id TEXT, provider_match_id TEXT, provider_event_id TEXT, match_id INTEGER, team_id TEXT, player_id TEXT, event_type TEXT, minute REAL, second REAL, period INTEGER, x REAL, y REAL, end_x REAL, end_y REAL, outcome TEXT, raw_event_json TEXT, provenance_id TEXT, confidence_label TEXT, warnings TEXT, created_at TEXT)",
    "provider_player_ids": "CREATE TABLE IF NOT EXISTS provider_player_ids (provider_player_id_row_id INTEGER PRIMARY KEY, provider_name TEXT, provider_player_id TEXT, canonical_player_id TEXT, player_name TEXT, team TEXT, confidence_label TEXT, created_at TEXT, UNIQUE(provider_name, provider_player_id))",
    "unresolved_player_mappings": "CREATE TABLE IF NOT EXISTS unresolved_player_mappings (unresolved_player_mapping_id INTEGER PRIMARY KEY, provider_name TEXT, provider_player_id TEXT, player_name TEXT, team TEXT, warning TEXT, raw_record_json TEXT, created_at TEXT)",
    "aggregate_player_or_team_stats": "CREATE TABLE IF NOT EXISTS aggregate_player_or_team_stats (aggregate_stat_id INTEGER PRIMARY KEY, source_id TEXT, match_id INTEGER, entity_type TEXT, entity_id TEXT, stat_name TEXT, stat_value REAL, confidence_label TEXT, raw_record_json TEXT, provenance_id TEXT, created_at TEXT)",
    "event_lineups": "CREATE TABLE IF NOT EXISTS event_lineups (event_lineup_id INTEGER PRIMARY KEY, source_id TEXT, match_id INTEGER, team_id TEXT, player_id TEXT, player_name TEXT, lineup_role TEXT, position TEXT, shirt_number TEXT, confidence_label TEXT, warning TEXT, raw_record_json TEXT, provenance_id TEXT, created_at TEXT)",
    "event_substitutions": "CREATE TABLE IF NOT EXISTS event_substitutions (event_substitution_id INTEGER PRIMARY KEY, source_id TEXT, match_id INTEGER, team_id TEXT, player_on_id TEXT, player_off_id TEXT, minute REAL, second REAL, reason TEXT, confidence_label TEXT, warning TEXT, raw_record_json TEXT, provenance_id TEXT, created_at TEXT)",
    "positional_snapshots": "CREATE TABLE IF NOT EXISTS positional_snapshots (positional_snapshot_id INTEGER PRIMARY KEY, source_id TEXT, match_id INTEGER, provider_event_id TEXT, player_id TEXT, team_id TEXT, x REAL, y REAL, ball_x REAL, ball_y REAL, frame_time REAL, positional_confidence_label TEXT, raw_record_json TEXT, provenance_id TEXT, created_at TEXT)",
    "evo_devo_genomes": "CREATE TABLE IF NOT EXISTS evo_devo_genomes (evo_devo_genome_id INTEGER PRIMARY KEY, genome_name TEXT, genome_json TEXT, created_at TEXT)",
    "evo_devo_runs": "CREATE TABLE IF NOT EXISTS evo_devo_runs (evo_devo_run_id INTEGER PRIMARY KEY, run_id TEXT UNIQUE, genome_id INTEGER, started_at TEXT, finished_at TEXT, status TEXT)",
    "evo_devo_candidate_results": "CREATE TABLE IF NOT EXISTS evo_devo_candidate_results (evo_devo_candidate_result_id INTEGER PRIMARY KEY, run_id TEXT, candidate_name TEXT, metric_name TEXT, metric_value REAL, created_at TEXT)",
    "system_genome_registry": "CREATE TABLE IF NOT EXISTS system_genome_registry (system_genome_registry_id INTEGER PRIMARY KEY, genome_name TEXT, genome_version TEXT, genome_json TEXT, active INTEGER, created_at TEXT)",
    "team_match_stats": "CREATE TABLE IF NOT EXISTS team_match_stats (team_match_stat_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, stat_name TEXT, stat_value REAL, created_at TEXT)",
    "player_match_stats": "CREATE TABLE IF NOT EXISTS player_match_stats (player_match_stat_id INTEGER PRIMARY KEY, match_id INTEGER, player_id INTEGER, stat_name TEXT, stat_value REAL, created_at TEXT)",
    "coach_team_history": "CREATE TABLE IF NOT EXISTS coach_team_history (coach_team_history_id INTEGER PRIMARY KEY, coach_id INTEGER, team_id INTEGER, start_date TEXT, end_date TEXT, created_at TEXT)",
    "coach_strategy_profiles": "CREATE TABLE IF NOT EXISTS coach_strategy_profiles (coach_strategy_profile_id INTEGER PRIMARY KEY, coach_id INTEGER, profile_data TEXT, created_at TEXT)",
    "team_strategy_profiles": "CREATE TABLE IF NOT EXISTS team_strategy_profiles (team_strategy_profile_id INTEGER PRIMARY KEY, team_id INTEGER, profile_data TEXT, created_at TEXT)",
    "player_form_features": "CREATE TABLE IF NOT EXISTS player_form_features (player_form_feature_id INTEGER PRIMARY KEY, player_id INTEGER, match_id INTEGER, form_score REAL, created_at TEXT)",
    "lineup_chemistry_features": "CREATE TABLE IF NOT EXISTS lineup_chemistry_features (lineup_chemistry_feature_id INTEGER PRIMARY KEY, lineup_id INTEGER, chemistry_score REAL, created_at TEXT)",
    "player_chemistry_features": "CREATE TABLE IF NOT EXISTS player_chemistry_features (player_chemistry_feature_id INTEGER PRIMARY KEY, match_id INTEGER, player_id INTEGER, teammate_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "substitution_features": "CREATE TABLE IF NOT EXISTS substitution_features (substitution_feature_id INTEGER PRIMARY KEY, substitution_id INTEGER, feature_name TEXT, feature_value REAL, created_at TEXT)",
    "news_articles": "CREATE TABLE IF NOT EXISTS news_articles (news_article_id INTEGER PRIMARY KEY, title TEXT, source TEXT, published_at TEXT, created_at TEXT)",
    "news_context_features": "CREATE TABLE IF NOT EXISTS news_context_features (news_context_feature_id INTEGER PRIMARY KEY, match_id INTEGER, feature_name TEXT, feature_value REAL, created_at TEXT)",
    "news_evidence_items": "CREATE TABLE IF NOT EXISTS news_evidence_items (news_evidence_item_id INTEGER PRIMARY KEY, news_article_id INTEGER, entity_type TEXT, entity_name TEXT, evidence_text TEXT, confidence REAL, created_at TEXT)",
    "coach_strategy_features": "CREATE TABLE IF NOT EXISTS coach_strategy_features (coach_strategy_feature_id INTEGER PRIMARY KEY, match_id INTEGER, team_id INTEGER, coach_id INTEGER, feature_name TEXT, feature_value REAL, missing_data_warning TEXT, created_at TEXT)",
    "credit_reports": "CREATE TABLE IF NOT EXISTS credit_reports (credit_report_id INTEGER PRIMARY KEY, match_id INTEGER, report_data TEXT, created_at TEXT)",
}


def _table_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {row[1] for row in rows}


def _backup_table(conn: sqlite3.Connection, table_name: str) -> str:
    suffix = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    backup_name = f"{table_name}_backup_{suffix}"
    conn.execute(f"ALTER TABLE {table_name} RENAME TO {backup_name}")
    conn.execute(
        """
        INSERT INTO audit_events (event_type, entity_name, event_payload, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (
            "schema_table_backup",
            table_name,
            f"Renamed incompatible table to {backup_name} before recreating schema.",
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    return backup_name


def _record_schema_version(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO schema_migrations (version, description, applied_at)
        VALUES (?, ?, ?)
        """,
        (
            SCHEMA_VERSION,
            "Canonical versioned schema with additive MVP, walk-forward, and Evo-Dev tables.",
            datetime.now(timezone.utc).isoformat(),
        ),
    )


def _ensure_ratings_history_schema(conn: sqlite3.Connection) -> None:
    required = {
        "match_id",
        "date",
        "team",
        "opponent",
        "is_home",
        "neutral",
        "pre_match_elo",
        "opponent_pre_match_elo",
        "elo_difference",
        "post_match_elo",
        "elo_change",
        "result",
        "competition",
        "competition_weight",
        "goal_difference_multiplier",
    }
    existing = _table_columns(conn, "ratings_history")
    if existing and not required.issubset(existing):
        _backup_table(conn, "ratings_history")
        conn.execute(TABLES["ratings_history"])


def _ensure_team_form_features_schema(conn: sqlite3.Connection) -> None:
    required = {
        "match_id",
        "team",
        "opponent",
        "last_5_points_per_game",
        "last_10_points_per_game",
        "last_5_goals_for",
        "last_5_goals_against",
        "last_10_goals_for",
        "last_10_goals_against",
        "clean_sheet_rate_last_5",
        "clean_sheet_rate_last_10",
        "failed_to_score_rate_last_5",
        "failed_to_score_rate_last_10",
        "home_form_points_per_game",
        "away_form_points_per_game",
        "neutral_form_points_per_game",
        "recent_form_score",
    }
    existing = _table_columns(conn, "team_form_features")
    if existing and not required.issubset(existing):
        _backup_table(conn, "team_form_features")
        conn.execute(TABLES["team_form_features"])


def _ensure_feature_rows_schema(conn: sqlite3.Connection) -> None:
    required = {
        "match_id",
        "result_label",
        "home_pre_match_elo",
        "away_pre_match_elo",
        "home_last_5_points_per_game",
        "away_last_5_points_per_game",
        "home_advantage_applies",
        "data_coverage_score",
        "home_manager_change_known",
        "away_manager_change_known",
        "missing_data_warnings",
    }
    existing = _table_columns(conn, "feature_rows")
    if existing and not required.issubset(existing):
        _backup_table(conn, "feature_rows")
        conn.execute(TABLES["feature_rows"])


def _ensure_manager_change_features_schema(conn: sqlite3.Connection) -> None:
    existing = _table_columns(conn, "manager_change_features")
    if not existing:
        return
    columns = {
        "date": "TEXT",
        "team": "TEXT",
        "manager_id": "INTEGER",
        "manager_name": "TEXT",
        "feature_available_date": "TEXT",
        "manager_changed_recently": "INTEGER",
        "matches_since_manager_change": "INTEGER",
        "days_since_manager_change": "INTEGER",
        "manager_first_3_games_record_before_match": "REAL",
        "manager_first_5_games_record_before_match": "REAL",
        "manager_first_10_games_record_before_match": "REAL",
        "manager_historical_points_per_game_before_match": "REAL",
        "manager_historical_goal_difference_before_match": "REAL",
        "team_form_before_manager_change": "REAL",
        "team_form_since_manager_change_before_match": "REAL",
        "manager_bounce_signal": "REAL",
        "manager_settling_period_signal": "REAL",
    }
    for column, column_type in columns.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE manager_change_features ADD COLUMN {column} {column_type}")


def _ensure_walk_forward_predictions_schema(conn: sqlite3.Connection) -> None:
    existing = _table_columns(conn, "walk_forward_predictions")
    if not existing:
        return
    columns = {
        "state_snapshot_id": "INTEGER",
        "prediction_order": "INTEGER",
        "result_revealed": "INTEGER DEFAULT 0",
    }
    for column, column_type in columns.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE walk_forward_predictions ADD COLUMN {column} {column_type}")


def _ensure_validation_splits_schema(conn: sqlite3.Connection) -> None:
    existing = _table_columns(conn, "validation_splits")
    if not existing:
        return
    columns = {
        "match_id": "INTEGER",
        "date": "TEXT",
        "split_order": "INTEGER",
        "usage_policy": "TEXT",
    }
    for column, column_type in columns.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE validation_splits ADD COLUMN {column} {column_type}")


def _ensure_model_registry_schema(conn: sqlite3.Connection) -> None:
    existing = _table_columns(conn, "model_registry")
    if not existing:
        return
    columns = {
        "genome_version": "TEXT",
        "model_type": "TEXT",
        "feature_schema_path": "TEXT",
        "training_start": "TEXT",
        "training_end": "TEXT",
        "validation_start": "TEXT",
        "validation_end": "TEXT",
        "walk_forward_backtest_id": "TEXT",
        "accuracy": "REAL",
        "log_loss": "REAL",
        "brier_score": "REAL",
        "calibration_error": "REAL",
        "draw_quality": "REAL",
        "data_coverage": "REAL",
        "promoted_to_champion": "INTEGER DEFAULT 0",
    }
    for column, column_type in columns.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE model_registry ADD COLUMN {column} {column_type}")


def _ensure_source_registry_schema(conn: sqlite3.Connection) -> None:
    existing = _table_columns(conn, "source_registry")
    if not existing:
        return
    columns = {
        "access_mode": "TEXT",
        "auto_fetch_allowed": "INTEGER",
        "manual_download_required": "INTEGER",
        "api_key_env_var": "TEXT",
        "rate_limit_policy": "TEXT",
        "cache_ttl_hours": "INTEGER",
        "source_url": "TEXT",
        "terms_url": "TEXT",
        "fetch_priority": "INTEGER",
        "fetch_status": "TEXT",
        "last_fetch_attempt_at": "TEXT",
        "last_successful_fetch_at": "TEXT",
        "failure_reason": "TEXT",
        "forbidden_fields": "TEXT",
        "allowed_data_layers": "TEXT",
        "offline_cache_available": "INTEGER",
        "raw_cache_path": "TEXT",
    }
    for column, column_type in columns.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE source_registry ADD COLUMN {column} {column_type}")


def _ensure_matches_schema(conn: sqlite3.Connection) -> None:
    existing = _table_columns(conn, "matches")
    if not existing:
        return
    if "home_manager" not in existing:
        conn.execute("ALTER TABLE matches ADD COLUMN home_manager TEXT")
    if "away_manager" not in existing:
        conn.execute("ALTER TABLE matches ADD COLUMN away_manager TEXT")


def create_schema(db_path: str | Path) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        for create_sql in TABLES.values():
            cursor.execute(create_sql)
        _ensure_matches_schema(conn)
        _ensure_ratings_history_schema(conn)
        _ensure_team_form_features_schema(conn)
        _ensure_feature_rows_schema(conn)
        _ensure_manager_change_features_schema(conn)
        _ensure_walk_forward_predictions_schema(conn)
        _ensure_validation_splits_schema(conn)
        _ensure_model_registry_schema(conn)
        _ensure_source_registry_schema(conn)
        _record_schema_version(conn)
        conn.commit()


def main() -> None:
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "data/processed/football_intelligence.sqlite3"
    create_schema(path)
    print(f"Created schema at {path}")


if __name__ == "__main__":
    main()
