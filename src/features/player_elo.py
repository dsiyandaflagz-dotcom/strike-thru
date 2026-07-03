from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection, safe_read_table
from src.database.schema import create_schema


STARTING_PLAYER_ELO = 1500.0
PLAYER_ELO_K = 12.0
REPORT_PATH = Path("reports/player_elo_report.csv")


def build_player_elo_history(
    matches: pd.DataFrame,
    participation: pd.DataFrame,
    *,
    result_revealed: bool = True,
) -> pd.DataFrame:
    """Chronologically update player Elo only after match results are revealed."""
    if matches.empty or participation.empty:
        return pd.DataFrame(columns=[
            "player_id", "match_id", "player_elo_pre_match", "post_match_elo",
            "elo_change", "player_elo_confidence", "missing_data_warning",
        ])
    ordered = matches.copy()
    ordered["date"] = pd.to_datetime(ordered["date"], errors="coerce")
    ordered = ordered.sort_values(["date", "match_id"]).reset_index(drop=True)
    ratings: dict[str, float] = {}
    played_minutes: dict[str, float] = {}
    rows: list[dict[str, Any]] = []
    for _, match in ordered.iterrows():
        match_id = int(match["match_id"])
        match_players = participation[participation["match_id"].astype(str) == str(match_id)].copy()
        for _, player in match_players.iterrows():
            player_id = str(player["player_id"])
            minutes = _float(player.get("minutes"), 0.0)
            pre = ratings.get(player_id, STARTING_PLAYER_ELO)
            prior_minutes = played_minutes.get(player_id, 0.0)
            confidence = _confidence(prior_minutes, minutes, player.get("mapping_confidence", "high"))
            warning = "" if confidence != "low" else "small sample or low minutes; player Elo downgraded"
            change = 0.0
            post = pre
            if result_revealed:
                actual = _player_actual(match, player)
                expected = _expected_score(pre, _team_average_pre(match_players, ratings, player))
                minute_weight = min(1.0, max(0.0, minutes / 90.0))
                if confidence == "low":
                    minute_weight *= 0.35
                change = PLAYER_ELO_K * minute_weight * (actual - expected)
                post = pre + change
                ratings[player_id] = post
                played_minutes[player_id] = prior_minutes + minutes
            else:
                warning = "result not revealed; player Elo not updated"
            rows.append({
                "player_id": player_id,
                "match_id": match_id,
                "date": match["date"].date().isoformat() if not pd.isna(match["date"]) else None,
                "player_elo_pre_match": pre,
                "post_match_elo": post,
                "elo_change": change,
                "player_elo_confidence": confidence,
                "mapping_confidence": str(player.get("mapping_confidence", "high")),
                "minutes": minutes,
                "missing_data_warning": warning,
                "result_revealed": bool(result_revealed),
            })
    return pd.DataFrame(rows)


def generate_player_elo(db_path: str | Path, report_path: str | Path = REPORT_PATH) -> pd.DataFrame:
    create_schema(db_path)
    matches = safe_read_table(db_path, "matches")
    participation = _participation_from_db(db_path)
    history = build_player_elo_history(matches, participation, result_revealed=True)
    _store_player_elo(db_path, history)
    _write(history, report_path)
    return history


def _participation_from_db(db_path: str | Path) -> pd.DataFrame:
    stats = safe_read_table(db_path, "player_match_stats")
    lineups = safe_read_table(db_path, "event_lineups")
    rows: list[dict[str, Any]] = []
    if not stats.empty:
        for (match_id, player_id), group in stats.groupby(["match_id", "player_id"], dropna=False):
            minutes = _stat_value(group, "minutes")
            rows.append({"match_id": match_id, "player_id": player_id, "minutes": minutes, "mapping_confidence": "high"})
    if not lineups.empty:
        for _, row in lineups.dropna(subset=["match_id", "player_id"]).iterrows():
            if any(str(item["match_id"]) == str(row["match_id"]) and str(item["player_id"]) == str(row["player_id"]) for item in rows):
                continue
            role = str(row.get("lineup_role", "")).lower()
            rows.append({
                "match_id": row["match_id"],
                "player_id": row["player_id"],
                "minutes": 90.0 if role in {"starting_xi", "starter", "starting"} else 0.0,
                "mapping_confidence": row.get("confidence_label", "low"),
            })
    return pd.DataFrame(rows)


def _player_actual(match: pd.Series, player: pd.Series) -> float:
    team_id = str(player.get("team_id", ""))
    home_team_id = str(match.get("home_team_id", ""))
    away_team_id = str(match.get("away_team_id", ""))
    home_score = int(match.get("home_score", 0) or 0)
    away_score = int(match.get("away_score", 0) or 0)
    if (team_id and team_id == home_team_id) or str(player.get("side", "")).lower() == "home":
        if home_score > away_score:
            return 1.0
        if home_score == away_score:
            return 0.5
        return 0.0
    if (team_id and team_id == away_team_id) or str(player.get("side", "")).lower() == "away":
        if away_score > home_score:
            return 1.0
        if away_score == home_score:
            return 0.5
        return 0.0
    return 0.5


def _team_average_pre(match_players: pd.DataFrame, ratings: dict[str, float], player: pd.Series) -> float:
    opponents = match_players[match_players.get("team_id", "").astype(str) != str(player.get("team_id", ""))] if "team_id" in match_players.columns else pd.DataFrame()
    ids = opponents["player_id"].astype(str).tolist() if not opponents.empty else []
    if not ids:
        return STARTING_PLAYER_ELO
    return float(sum(ratings.get(player_id, STARTING_PLAYER_ELO) for player_id in ids) / len(ids))


def _expected_score(player_elo: float, opponent_average: float) -> float:
    return float(1 / (1 + 10 ** ((opponent_average - player_elo) / 400)))


def _confidence(prior_minutes: float, match_minutes: float, mapping_confidence: Any) -> str:
    if str(mapping_confidence).lower() in {"ambiguous", "unresolved", "low", "none"}:
        return "low"
    if prior_minutes + match_minutes < 180.0 or match_minutes < 30.0:
        return "low"
    if prior_minutes + match_minutes < 900.0:
        return "medium"
    return "high"


def _store_player_elo(db_path: str | Path, history: pd.DataFrame) -> None:
    if history.empty:
        return
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO player_elo_history
                (player_id, match_id, pre_match_elo, post_match_elo, elo_change, mapping_confidence, missing_data_warning, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["player_id"],
                    int(row["match_id"]),
                    float(row["player_elo_pre_match"]),
                    float(row["post_match_elo"]),
                    float(row["elo_change"]),
                    row["mapping_confidence"],
                    row["missing_data_warning"],
                    pd.Timestamp.utcnow().isoformat(),
                )
                for _, row in history.iterrows()
            ],
        )
        for player_id, rows in history.groupby("player_id"):
            latest = rows.sort_values("match_id").iloc[-1]
            conn.execute(
                """
                INSERT OR REPLACE INTO current_player_elo (player_id, rating, mapping_confidence, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    player_id,
                    float(latest["post_match_elo"]),
                    latest["mapping_confidence"],
                    pd.Timestamp.utcnow().isoformat(),
                ),
            )
        conn.commit()


def _stat_value(frame: pd.DataFrame, stat_name: str) -> float:
    if frame.empty or "stat_name" not in frame.columns or "stat_value" not in frame.columns:
        return 0.0
    values = pd.to_numeric(frame[frame["stat_name"] == stat_name]["stat_value"], errors="coerce").dropna()
    return float(values.sum()) if not values.empty else 0.0


def _float(value: Any, default: float) -> float:
    try:
        return default if value is None or pd.isna(value) else float(value)
    except (TypeError, ValueError):
        return default


def _write(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)

