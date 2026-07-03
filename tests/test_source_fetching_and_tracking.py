from __future__ import annotations

from pathlib import Path

import yaml

from src.data.fetching.fetch_cache import cache_raw_response
from src.data.fetching.fetch_policy import validate_fetch_allowed
from src.data.fetching.source_fetcher import fetch_source
from src.evo_dev.protected_hubs import check_mutation_allowed, list_protected_hubs
from src.evo_dev.source_fetch_mistakes import list_source_fetch_mistakes
from src.evo_dev.source_strategy_mutation import build_source_strategy_mutation_plan
from src.evo_dev.system_integration_audit import run_system_integration_audit
from src.tracking.competition_tracker import CompetitionTracker
from src.tracking.live_game_monitor import LiveGameMonitor, LiveSnapshot
from src.tracking.post_match_update import PostMatchUpdateService
from src.tracking.top5_config import Top5LeagueConfig


def _source_config(tmp_path: Path) -> dict:
    return {
        "database_path": str(tmp_path / "football.sqlite3"),
        "registered_sources": {
            "safe_static": {
                "enabled": True,
                "access_mode": "automatic_static_file",
                "auto_fetch_allowed": True,
                "manual_download_required": False,
                "requires_api_key": False,
                "licence_or_usage_notes": "Permitted static test source.",
                "allowed_data_layers": ["fixtures"],
                "forbidden_fields": ["odds", "bookmaker", "prediction"],
            },
            "manual_events": {
                "enabled": True,
                "access_mode": "manual_download",
                "auto_fetch_allowed": False,
                "manual_download_required": True,
                "licence_or_usage_notes": "Manual test source.",
                "allowed_data_layers": ["events"],
            },
            "api_source": {
                "enabled": True,
                "access_mode": "automatic_api",
                "auto_fetch_allowed": True,
                "manual_download_required": False,
                "requires_api_key": True,
                "api_key_env_var": "MISSING_TEST_KEY",
                "licence_or_usage_notes": "Permitted API test source.",
                "allowed_data_layers": ["fixtures"],
            },
            "blocked_odds": {
                "enabled": False,
                "access_mode": "blocked",
                "auto_fetch_allowed": False,
                "manual_download_required": False,
                "is_blocked": True,
                "blocked_reason": "Forbidden source.",
                "licence_or_usage_notes": "Blocked.",
                "allowed_data_layers": ["odds"],
            },
        },
    }


def _tracking_config() -> dict:
    return {
        "tracking": {
            "top_5_major_leagues": [
                {"competition_key": "england_premier_league", "display_name": "English Premier League", "country": "England", "continent": "Europe", "confederation": "UEFA", "competition_type": "domestic_league", "enabled": True},
                {"competition_key": "spain_la_liga", "display_name": "Spanish La Liga", "country": "Spain", "continent": "Europe", "confederation": "UEFA", "competition_type": "domestic_league", "enabled": True},
                {"competition_key": "italy_serie_a", "display_name": "Italian Serie A", "country": "Italy", "continent": "Europe", "confederation": "UEFA", "competition_type": "domestic_league", "enabled": True},
                {"competition_key": "germany_bundesliga", "display_name": "German Bundesliga", "country": "Germany", "continent": "Europe", "confederation": "UEFA", "competition_type": "domestic_league", "enabled": True},
                {"competition_key": "france_ligue_1", "display_name": "French Ligue 1", "country": "France", "continent": "Europe", "confederation": "UEFA", "competition_type": "domestic_league", "enabled": True},
            ],
            "source_priority": {
                "fixtures": ["safe_static"],
                "live_scores": ["api_source"],
            },
        }
    }


def test_source_fetch_policy_blocks_manual_api_and_forbidden_sources(tmp_path):
    config = _source_config(tmp_path)
    assert validate_fetch_allowed({**config["registered_sources"]["safe_static"], "name": "safe_static"}).allowed
    assert not validate_fetch_allowed({**config["registered_sources"]["manual_events"], "name": "manual_events"}).allowed
    assert not validate_fetch_allowed({**config["registered_sources"]["api_source"], "name": "api_source"}).allowed
    assert not validate_fetch_allowed({**config["registered_sources"]["blocked_odds"], "name": "blocked_odds"}).allowed


def test_fetch_dry_run_offline_cache_and_provenance(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = _source_config(tmp_path)
    dry = fetch_source("safe_static", config, dry_run=True)
    assert dry.status == "dry_run_allowed"
    cached = cache_raw_response("safe_static", {"fixtures": []}, {"test": True}, root_dir=tmp_path / "data" / "raw")
    assert cached.checksum
    offline = fetch_source("safe_static", config, offline_cache_only=True)
    assert offline.status in {"offline_cache_available", "offline_cache_missing"}
    fetched = fetch_source("safe_static", config)
    assert fetched.checksum
    assert fetched.provenance_id


def test_evo_dev_source_policy_guards_and_mistakes():
    hubs = set(list_protected_hubs())
    assert "source_policy_guard" in hubs
    assert not check_mutation_allowed("source_policy_guard", {"source_policy_guard"}).allowed
    mistakes = list_source_fetch_mistakes()
    assert "FORBIDDEN_FIELD_FETCHED" in mistakes
    plan = build_source_strategy_mutation_plan("FORBIDDEN_FIELD_FETCHED")
    assert plan.kill_candidate


def test_system_integration_audit_reads_source_policy(tmp_path):
    default = tmp_path / "default.yaml"
    data_sources = tmp_path / "data_sources.yaml"
    default.write_text(yaml.safe_dump({"default_optimizer": "evo_dev_delayed_bo", "bo_activation_valid_evaluations": 50}), encoding="utf-8")
    data_sources.write_text(yaml.safe_dump(_source_config(tmp_path)), encoding="utf-8")
    audit = run_system_integration_audit(default, data_sources)
    assert any(finding.check == "default_optimizer" and finding.passed for finding in audit.findings)
    assert any(finding.check == "manual_only_not_auto_fetched" and finding.passed for finding in audit.findings)


def test_top5_tracking_config_and_live_fallback(tmp_path):
    config = _tracking_config()
    source_config = _source_config(tmp_path)
    assert Top5LeagueConfig(config).validate_top5_config()["valid"]
    tracker = CompetitionTracker(config, tmp_path / "tracking.sqlite3")
    competitions = tracker.sync_tracked_competitions("2026-2027", "2026-07-03")
    assert len(competitions) == 5
    monitor = LiveGameMonitor(config, source_config, tmp_path / "tracking.sqlite3")
    status = monitor.get_live_coverage_status(1)
    assert status["tier"] == 0


def test_live_snapshot_cutoff_and_final_confirmation_required(tmp_path):
    config = _tracking_config()
    source_config = _source_config(tmp_path)
    monitor = LiveGameMonitor(config, source_config, tmp_path / "tracking.sqlite3")
    snapshot = LiveSnapshot(match_id=1, source_id="safe_static", fetched_at="2026-07-03T12:00:00+00:00", minute=55, period="2", status="live")
    assert not monitor.validate_live_snapshot(snapshot, current_minute=50)["valid"]
    service = PostMatchUpdateService(config, tmp_path / "tracking.sqlite3")
    blocked = service.ingest_final_stats_if_available(1)
    assert not blocked["updated"]
    service.confirm_final_result(1)
    assert service.update_team_memory_after_final(1)["updated"]

