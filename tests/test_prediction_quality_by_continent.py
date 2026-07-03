import pandas as pd

from src.evaluation.continent_quality import continent_quality_report


def test_prediction_quality_by_continent() -> None:
    report = continent_quality_report(pd.DataFrame([{"continent": "Asia", "result_label": 2, "predicted_label": 2}]))
    assert report.loc[0, "continent"] == "Asia"
    assert report.loc[0, "accuracy"] == 1.0

