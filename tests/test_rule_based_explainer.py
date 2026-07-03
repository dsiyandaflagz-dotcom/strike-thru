from src.explanations.rule_based_explainer import build_rule_based_explanation, explain_prediction


def test_rule_based_explainer_uses_only_supplied_features() -> None:
    features = {
        "elo_difference": 120,
        "home_last_5_points_per_game": 2.2,
        "away_last_5_points_per_game": 1.0,
        "home_advantage_applies": 1,
        "missing_advanced_data_warning": 1,
        "missing_data_warnings": "manager_change_features_missing",
    }

    explanation = build_rule_based_explanation(features, {
        "home_win_probability": 0.55,
        "draw_probability": 0.25,
        "away_win_probability": 0.20,
    })

    assert "Home team has a meaningful pre-match Elo advantage." in explanation["key_reasons"]
    assert "Home team has stronger recent points-per-game form." in explanation["key_reasons"]
    assert "Venue feature indicates home advantage applies." in explanation["key_reasons"]
    assert "manager_change_features_missing" in explanation["missing_data_warnings"]
    assert all("odds" not in item.lower() for item in explanation["key_reasons"] + explanation["risk_factors"])


def test_rule_based_explainer_reports_missing_features() -> None:
    explanation = explain_prediction(None)

    assert explanation["key_reasons"] == []
    assert "feature_data_missing" in explanation["missing_data_warnings"]
    assert explanation["risk_factors"]


def test_rule_based_explainer_neutral_venue_is_risk_factor() -> None:
    explanation = explain_prediction({
        "elo_difference": 10,
        "home_last_5_points_per_game": 1.1,
        "away_last_5_points_per_game": 1.0,
        "home_advantage_applies": 0,
        "missing_advanced_data_warning": 0,
        "missing_data_warnings": "",
    })

    assert "Neutral venue removes the usual home-advantage feature." in explanation["risk_factors"]

