from src.dashboard.page_modules.predict import PREDICTION_TABS


def test_predict_page_has_required_data_coverage_and_diagnostic_tabs() -> None:
    assert "Data Coverage" in PREDICTION_TABS
    assert "Model Diagnostics" in PREDICTION_TABS
    assert "Live Context" in PREDICTION_TABS


