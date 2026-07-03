import pandas as pd

from src.evaluation.league_quality import league_quality_report


def test_prediction_quality_by_league() -> None:
    report = league_quality_report(pd.DataFrame([{"league": "L", "result_label": 1, "predicted_label": 1}]))
    assert report.loc[0, "league"] == "L"
    assert report.loc[0, "match_count"] == 1

