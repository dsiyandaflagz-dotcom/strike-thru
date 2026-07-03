from src.dashboard.page_modules.predict import PREDICT_SECTION_ORDER


def test_selected_match_context_appears_before_prediction_output() -> None:
    assert PREDICT_SECTION_ORDER.index("selected_match_context") < PREDICT_SECTION_ORDER.index("prediction")


