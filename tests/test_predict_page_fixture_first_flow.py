from src.dashboard.page_modules.predict import PREDICT_MODES, PREDICT_SECTION_ORDER


def test_predict_page_starts_with_fixture_first_flow() -> None:
    assert PREDICT_MODES[0] == "Select from fixtures"
    assert PREDICT_SECTION_ORDER[:4] == [
        "date/as_of_date",
        "active_competitions",
        "fixture_list",
        "selected_match",
    ]


