from __future__ import annotations

from typing import Any, Mapping


def _as_float(features: Mapping[str, Any], key: str, default: float = 0.0) -> float:
    try:
        value = features.get(key, default)
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _warnings(features: Mapping[str, Any]) -> list[str]:
    raw = features.get("missing_data_warnings", "")
    warnings = [item for item in str(raw).split(";") if item]
    if _as_float(features, "missing_advanced_data_warning", 0.0) >= 1.0:
        warnings.append("advanced_data_missing_neutral_defaults_used")
    return sorted(set(warnings))


def build_rule_based_explanation(
    features: Mapping[str, Any] | None,
    probabilities: Mapping[str, float] | None = None,
) -> dict[str, list[str]]:
    """Explain predictions only from supplied pre-match feature values."""
    if not features:
        return {
            "key_reasons": [],
            "risk_factors": ["No pre-match features were supplied."],
            "missing_data_warnings": ["feature_data_missing"],
        }

    key_reasons: list[str] = []
    risk_factors: list[str] = []

    elo_difference = _as_float(features, "elo_difference")
    if elo_difference >= 75:
        key_reasons.append("Home team has a meaningful pre-match Elo advantage.")
    elif elo_difference <= -75:
        key_reasons.append("Away team has a meaningful pre-match Elo advantage.")
    else:
        risk_factors.append("Pre-match Elo difference is small, so team-strength signal is limited.")

    home_form = _as_float(features, "home_last_5_points_per_game", 1.0)
    away_form = _as_float(features, "away_last_5_points_per_game", 1.0)
    form_gap = home_form - away_form
    if form_gap >= 0.5:
        key_reasons.append("Home team has stronger recent points-per-game form.")
    elif form_gap <= -0.5:
        key_reasons.append("Away team has stronger recent points-per-game form.")
    else:
        risk_factors.append("Recent form is broadly balanced.")

    if _as_float(features, "home_advantage_applies", 0.0) >= 1.0:
        key_reasons.append("Venue feature indicates home advantage applies.")
    else:
        risk_factors.append("Neutral venue removes the usual home-advantage feature.")

    home_manager_known = _as_float(features, "home_manager_change_known", 0.0)
    away_manager_known = _as_float(features, "away_manager_change_known", 0.0)
    if home_manager_known or away_manager_known:
        if _as_float(features, "home_manager_change_days", 0.0) < 30 and home_manager_known:
            risk_factors.append("Home manager-change feature indicates a recent change.")
        if _as_float(features, "away_manager_change_days", 0.0) < 30 and away_manager_known:
            risk_factors.append("Away manager-change feature indicates a recent change.")

    if probabilities:
        home_prob = float(probabilities.get("home_win_probability", 0.0))
        away_prob = float(probabilities.get("away_win_probability", 0.0))
        draw_prob = float(probabilities.get("draw_probability", 0.0))
        if max(home_prob, away_prob, draw_prob) < 0.45:
            risk_factors.append("Predicted outcome probabilities are spread out rather than concentrated.")

    warnings = _warnings(features)
    if warnings:
        risk_factors.append("Some unavailable data was replaced with neutral defaults.")

    return {
        "key_reasons": key_reasons,
        "risk_factors": risk_factors,
        "missing_data_warnings": warnings,
    }


def explain_prediction(
    features: Mapping[str, Any] | None = None,
    probabilities: Mapping[str, float] | None = None,
) -> dict[str, list[str]]:
    return build_rule_based_explanation(features, probabilities)


def explain_prediction_text(features: Mapping[str, Any] | None = None) -> str:
    explanation = build_rule_based_explanation(features)
    if not explanation["key_reasons"] and not explanation["risk_factors"]:
        return "No explanation is available because no pre-match features were supplied."
    parts = explanation["key_reasons"] + explanation["risk_factors"]
    return " ".join(parts)

