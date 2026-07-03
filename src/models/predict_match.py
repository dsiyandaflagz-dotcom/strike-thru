from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import yaml

from ..database.db import safe_read_table
from ..database.schema import SCHEMA_VERSION, create_schema
from ..explanations.rule_based_explainer import build_rule_based_explanation
from ..features.build_feature_table import MODEL_FEATURE_COLUMNS
from ..features.team_form import NEUTRAL_DEFAULTS
from .elo_baseline import elo_baseline_probabilities
from .poisson_score_model import predict_scoreline


FEATURE_SCHEMA_VERSION = f"feature_rows:{SCHEMA_VERSION}"


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def get_database_path(config: dict[str, Any]) -> Path:
    return Path(config.get("database_path", config.get("database", {}).get("path", "data/processed/football_intelligence.sqlite3")))


def get_models_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("models_dir", "models"))


def _normalize_probabilities(probs: dict[str, float]) -> dict[str, float]:
    epsilon = 1e-6
    clean = {key: max(float(value), 0.0) + epsilon for key, value in probs.items()}
    total = sum(clean.values())
    if total <= 0:
        return {key: 1.0 / len(clean) for key in clean}
    return {key: value / total for key, value in clean.items()}


def _team_rating(db_path: str | Path, team: str, warnings: list[str]) -> float:
    current = safe_read_table(db_path, "current_team_elo")
    if current.empty:
        current = safe_read_table(db_path, "current_ratings")
    if not current.empty and "team" in current.columns:
        rows = current[current["team"] == team]
        if not rows.empty:
            value_col = "rating" if "rating" in rows.columns else "elo"
            return float(rows.iloc[0].get(value_col, 1500.0))
    warnings.append(f"{team}:pre_match_elo_defaulted")
    return 1500.0


def _recent_elo_change(db_path: str | Path, team: str) -> float:
    history = safe_read_table(db_path, "team_elo_history")
    if history.empty:
        history = safe_read_table(db_path, "ratings_history")
    if history.empty or "team" not in history.columns:
        return 0.0
    rows = history[history["team"] == team].copy()
    if rows.empty:
        return 0.0
    rows["date"] = pd.to_datetime(rows["date"], errors="coerce")
    latest = rows.sort_values(["date", "match_id"]).tail(1)
    return float(latest.iloc[0].get("elo_change", 0.0) or 0.0)


def _latest_form(db_path: str | Path, team: str, warnings: list[str]) -> dict[str, float]:
    forms = safe_read_table(db_path, "rolling_form_features")
    if forms.empty:
        forms = safe_read_table(db_path, "team_form_features")
    if not forms.empty and "team" in forms.columns:
        rows = forms[forms["team"] == team].copy()
        if not rows.empty:
            rows["date"] = pd.to_datetime(rows["date"], errors="coerce")
            latest = rows.sort_values(["date", "match_id"]).tail(1).iloc[0]
            return {key: float(latest.get(key, NEUTRAL_DEFAULTS[key]) or 0.0) for key in NEUTRAL_DEFAULTS}
    warnings.append(f"{team}:rolling_form_defaulted")
    return {key: float(value) for key, value in NEUTRAL_DEFAULTS.items()}


def _encoded_value(db_path: str | Path, column: str, encoded_column: str, value: str) -> int:
    feature_rows = safe_read_table(db_path, "feature_rows")
    if feature_rows.empty or column not in feature_rows.columns or encoded_column not in feature_rows.columns:
        return 0
    rows = feature_rows[feature_rows[column].astype(str) == str(value)]
    if rows.empty:
        return int(feature_rows[encoded_column].max()) + 1
    return int(rows.iloc[0][encoded_column])


def build_prediction_features(
    db_path: str | Path,
    home_team: str,
    away_team: str,
    neutral: int = 0,
    competition: str = "unknown",
    country: str = "unknown",
) -> dict[str, Any]:
    create_schema(db_path)
    warnings: list[str] = []
    home_elo = _team_rating(db_path, home_team, warnings)
    away_elo = _team_rating(db_path, away_team, warnings)
    home_form = _latest_form(db_path, home_team, warnings)
    away_form = _latest_form(db_path, away_team, warnings)
    advanced_warning = 1.0

    features: dict[str, Any] = {
        "home_pre_match_elo": home_elo,
        "away_pre_match_elo": away_elo,
        "elo_difference": home_elo - away_elo,
        "home_recent_elo_change": _recent_elo_change(db_path, home_team),
        "away_recent_elo_change": _recent_elo_change(db_path, away_team),
        "home_advantage_applies": 0 if int(neutral) else 1,
        "competition_weight": 1.0,
        "encoded_competition": _encoded_value(db_path, "competition", "encoded_competition", competition),
        "encoded_country": _encoded_value(db_path, "country", "encoded_country", country),
        "home_manager_change_days": 0.0,
        "away_manager_change_days": 0.0,
        "home_manager_change_matches": 0.0,
        "away_manager_change_matches": 0.0,
        "home_manager_change_known": 0.0,
        "away_manager_change_known": 0.0,
        "data_coverage_score": 1.0,
        "missing_advanced_data_warning": advanced_warning,
    }
    form_pairs = {
        "last_5_points_per_game": "last_5_points_per_game",
        "last_10_points_per_game": "last_10_points_per_game",
        "last_5_goals_for": "last_5_goals_for",
        "last_5_goals_against": "last_5_goals_against",
        "clean_sheet_rate_last_5": "clean_sheet_rate_last_5",
        "failed_to_score_rate_last_5": "failed_to_score_rate_last_5",
    }
    for output_name, form_key in form_pairs.items():
        features[f"home_{output_name}"] = float(home_form[form_key])
        features[f"away_{output_name}"] = float(away_form[form_key])

    if warnings:
        features["data_coverage_score"] = max(0.25, 1.0 - 0.125 * len(warnings))
    warnings.extend(["advanced_features_missing_neutral_defaults_used", "manager_change_features_missing"])
    features["missing_data_warnings"] = ";".join(sorted(set(warnings)))
    for column in MODEL_FEATURE_COLUMNS:
        features.setdefault(column, 0.0)
    return features


def _model_probabilities_for_all_classes(model: Any, X: pd.DataFrame) -> dict[str, float]:
    raw = model.predict_proba(X)
    probs = {0: 0.0, 1: 0.0, 2: 0.0}
    for idx, klass in enumerate(getattr(model, "classes_", [])):
        probs[int(klass)] = float(raw[0, idx])
    return {
        "away_win_probability": probs[0],
        "draw_probability": probs[1],
        "home_win_probability": probs[2],
    }


def _predict_result_probabilities(features: dict[str, Any], models_dir: Path, warnings: list[str]) -> tuple[dict[str, float], str]:
    model_path = models_dir / "result_model.joblib"
    feature_path = models_dir / "result_model_features.json"
    if model_path.exists() and feature_path.exists():
        try:
            model = joblib.load(model_path)
            feature_columns = json.loads(feature_path.read_text(encoding="utf-8"))
            X = pd.DataFrame([{column: float(features.get(column, 0.0)) for column in feature_columns}])
            return _normalize_probabilities(_model_probabilities_for_all_classes(model, X)), "trained_result_model"
        except Exception as exc:
            warnings.append(f"trained_result_model_unavailable:{exc.__class__.__name__}")

    baseline = elo_baseline_probabilities(float(features["elo_difference"]))
    return _normalize_probabilities({
        "home_win_probability": baseline["home_win"],
        "draw_probability": baseline["draw"],
        "away_win_probability": baseline["away_win"],
    }), "elo_baseline_fallback"


def _predict_expected_goals(features: dict[str, Any], models_dir: Path, warnings: list[str]) -> tuple[float, float, str]:
    home_path = models_dir / "home_goal_model.joblib"
    away_path = models_dir / "away_goal_model.joblib"
    feature_path = models_dir / "goal_model_features.json"
    if home_path.exists() and away_path.exists() and feature_path.exists():
        try:
            home_model = joblib.load(home_path)
            away_model = joblib.load(away_path)
            feature_columns = json.loads(feature_path.read_text(encoding="utf-8"))
            X = pd.DataFrame([{column: float(features.get(column, 0.0)) for column in feature_columns}])
            return (
                max(float(home_model.predict(X)[0]), 0.05),
                max(float(away_model.predict(X)[0]), 0.05),
                "trained_goal_models",
            )
        except Exception as exc:
            warnings.append(f"trained_goal_models_unavailable:{exc.__class__.__name__}")

    elo_diff = float(features["elo_difference"])
    home_expected = max(0.2, 1.35 + elo_diff / 700.0 + 0.15 * float(features["home_advantage_applies"]))
    away_expected = max(0.2, 1.10 - elo_diff / 750.0)
    return home_expected, away_expected, "elo_goal_fallback"


def _upset_risk(probs: dict[str, float]) -> float:
    home = probs["home_win_probability"]
    away = probs["away_win_probability"]
    draw = probs["draw_probability"]
    if home >= away and home >= draw:
        return float(away + 0.5 * draw)
    if away >= home and away >= draw:
        return float(home + 0.5 * draw)
    return float(home + away)


def _monte_carlo_distribution(
    expected_home_goals: float,
    expected_away_goals: float,
    n_simulations: int,
    seed: int,
) -> dict[str, float]:
    if n_simulations <= 0:
        return {}
    rng = np.random.default_rng(seed)
    home_goals = rng.poisson(expected_home_goals, size=n_simulations)
    away_goals = rng.poisson(expected_away_goals, size=n_simulations)
    counts: dict[str, int] = {}
    for home, away in zip(home_goals, away_goals):
        score = f"{int(home)}-{int(away)}"
        counts[score] = counts.get(score, 0) + 1
    top = sorted(counts.items(), key=lambda item: item[1], reverse=True)[:10]
    return {score: count / n_simulations for score, count in top}


def predict_match(
    home_team: str,
    away_team: str,
    neutral: int = 0,
    *,
    competition: str = "unknown",
    country: str = "unknown",
    config_path: str | Path = "configs/default.yaml",
    simulate: bool = False,
    n_simulations: int = 10000,
) -> dict[str, Any]:
    config = load_config(config_path)
    db_path = get_database_path(config)
    models_dir = get_models_dir(config)
    warnings: list[str] = []
    features = build_prediction_features(db_path, home_team, away_team, neutral, competition, country)
    probabilities, result_model_version = _predict_result_probabilities(features, models_dir, warnings)
    expected_home, expected_away, goal_model_version = _predict_expected_goals(features, models_dir, warnings)
    score_prediction = predict_scoreline(expected_home, expected_away)
    explanation = build_rule_based_explanation(features, probabilities)
    missing_warnings = sorted(set(
        [item for item in str(features.get("missing_data_warnings", "")).split(";") if item]
        + warnings
        + explanation["missing_data_warnings"]
    ))

    distribution = (
        _monte_carlo_distribution(expected_home, expected_away, n_simulations, int(config.get("random_seed", 42)))
        if simulate
        else {}
    )
    return {
        "home_team": home_team,
        "away_team": away_team,
        "home_win_probability": probabilities["home_win_probability"],
        "draw_probability": probabilities["draw_probability"],
        "away_win_probability": probabilities["away_win_probability"],
        "expected_goals_home": expected_home,
        "expected_goals_away": expected_away,
        "most_likely_score": f"{score_prediction.most_likely_score[0]}-{score_prediction.most_likely_score[1]}",
        "upset_risk": _upset_risk(probabilities),
        "data_coverage_score": float(features["data_coverage_score"]),
        "key_reasons": explanation["key_reasons"],
        "risk_factors": explanation["risk_factors"],
        "missing_data_warnings": missing_warnings,
        "monte_carlo_distribution": distribution,
        "model_version": f"{result_model_version}+{goal_model_version}",
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict a pre-match football outcome")
    parser.add_argument("--home", required=True, help="Home team display name")
    parser.add_argument("--away", required=True, help="Away team display name")
    parser.add_argument("--neutral", type=int, default=0, help="1 for neutral venue, otherwise 0")
    parser.add_argument("--competition", default="unknown", help="Competition name if known")
    parser.add_argument("--country", default="unknown", help="Country if known")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML")
    parser.add_argument("--simulate", action="store_true", help="Include Monte Carlo score distribution")
    parser.add_argument("--n-simulations", type=int, default=10000, help="Number of Monte Carlo simulations")
    args = parser.parse_args()
    result = predict_match(
        args.home,
        args.away,
        args.neutral,
        competition=args.competition,
        country=args.country,
        config_path=args.config,
        simulate=args.simulate,
        n_simulations=args.n_simulations,
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
