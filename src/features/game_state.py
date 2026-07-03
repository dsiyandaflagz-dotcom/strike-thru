from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import safe_read_table

from .event_window_features import build_event_window_features, events_for_live_minute


REPORT_PATH = Path("reports/game_state_feature_coverage.csv")


def build_game_state_features(
    db_path: str | Path,
    *,
    match_id: int,
    current_minute: float,
    neutral: int = 0,
    report_path: str | Path = REPORT_PATH,
) -> pd.DataFrame:
    """Build game-state features from sourced events up to the current live minute."""
    events = safe_read_table(db_path, "normalized_events")
    if events.empty:
        frame = _disabled("event data missing; game-state event features disabled")
        _write(frame, report_path)
        return frame
    live_events = events_for_live_minute(events, match_id=match_id, current_minute=current_minute)
    if live_events.empty:
        frame = _disabled("no events available up to current minute")
        _write(frame, report_path)
        return frame
    team_ids = sorted(str(value) for value in live_events["team_id"].dropna().astype(str).unique())
    home_team_id = team_ids[0] if team_ids else None
    away_team_id = team_ids[1] if len(team_ids) > 1 else None
    home_goals = _goals(live_events, home_team_id)
    away_goals = _goals(live_events, away_team_id)
    window = build_event_window_features(db_path, match_id=match_id, current_minute=current_minute)
    row = {
        "match_id": match_id,
        "current_minute": float(current_minute),
        "period": 1 if current_minute <= 45 else 2,
        "match_phase": _phase(current_minute),
        "neutral": int(neutral),
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "home_goals": home_goals,
        "away_goals": away_goals,
        "score_state": f"{home_goals}-{away_goals}",
        "red_card_state": int(_red_cards(live_events)),
        "substitution_count": int(_substitution_count(db_path, match_id, current_minute)),
        "shot_pressure": int((live_events["event_type"] == "shot").sum()),
        "event_pressure": int(len(live_events)),
        "territory_pressure": _territory_pressure(live_events),
        "passing_tempo": int((live_events["event_type"] == "pass").sum()),
        "game_state_instability_score": _instability(current_minute, home_goals, away_goals, live_events),
        "confidence_label": "medium" if _has_coordinates(live_events) else "low",
        "missing_data_warning": "" if _has_coordinates(live_events) else "limited game state; event coordinates missing or partial",
        "feature_disabled": False,
    }
    if not window.empty and not bool(window.iloc[0].get("feature_disabled", False)):
        row.update({
            "shots_last_5_min": int(window.iloc[0]["shots_last_5_min"]),
            "dangerous_possessions_last_10_min": int(window.iloc[0]["dangerous_possessions_last_10_min"]),
        })
    frame = pd.DataFrame([row])
    _write(frame, report_path)
    return frame


def _disabled(warning: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "feature_group": "game_state",
        "feature_disabled": True,
        "coverage_status": "missing",
        "confidence_label": "none",
        "missing_data_warning": warning,
    }])


def _goals(events: pd.DataFrame, team_id: str | None) -> int:
    if team_id is None:
        return 0
    team_events = events[events["team_id"].astype(str) == str(team_id)]
    goal_outcomes = team_events["outcome"].fillna("").astype(str).str.lower().isin(["goal", "scored"])
    return int(((team_events["event_type"] == "shot") & goal_outcomes).sum())


def _red_cards(events: pd.DataFrame) -> int:
    text = (events["outcome"].fillna("") + " " + events["raw_event_json"].fillna("")).str.lower()
    return int(((events["event_type"] == "card") & text.str.contains("red")).sum())


def _substitution_count(db_path: str | Path, match_id: int, current_minute: float) -> int:
    substitutions = safe_read_table(db_path, "event_substitutions")
    if substitutions.empty:
        return 0
    rows = substitutions[substitutions["match_id"].astype(str) == str(match_id)].copy()
    rows["minute"] = pd.to_numeric(rows["minute"], errors="coerce")
    return int((rows["minute"] <= float(current_minute)).sum())


def _territory_pressure(events: pd.DataFrame) -> float:
    if not _has_coordinates(events):
        return 0.0
    return float((pd.to_numeric(events["x"], errors="coerce").fillna(0.0) >= 80.0).mean())


def _instability(current_minute: float, home_goals: int, away_goals: int, events: pd.DataFrame) -> float:
    close_score = 1.0 if abs(home_goals - away_goals) <= 1 else 0.3
    late = min(1.0, float(current_minute) / 90.0)
    recent_cards = min(1.0, _red_cards(events) / 2.0)
    return float(min(1.0, 0.45 * close_score + 0.35 * late + 0.20 * recent_cards))


def _phase(minute: float) -> str:
    if minute < 15:
        return "opening"
    if minute < 45:
        return "first_half"
    if minute < 75:
        return "second_half"
    return "closing"


def _has_coordinates(events: pd.DataFrame) -> bool:
    return not events.empty and "x" in events.columns and "y" in events.columns and bool((events["x"].notna() & events["y"].notna()).any())


def _write(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)

