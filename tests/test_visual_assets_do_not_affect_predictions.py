from src.dashboard.services import predict_selected_match


def test_visual_assets_do_not_affect_prediction_outputs() -> None:
    tables = {}
    config = {}
    first = predict_selected_match(None, None, config, tables, visual_assets={"crest": "a.png"})
    second = predict_selected_match(None, None, config, tables, visual_assets={"crest": "b.png"})

    assert first == second

