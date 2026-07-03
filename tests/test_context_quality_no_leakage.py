import pandas as pd

from src.evaluation.context_quality import context_quality_report, reliability_label


def test_context_quality_small_samples_labelled_insufficient() -> None:
    report = context_quality_report(pd.DataFrame([{"continent": "Africa", "result_label": 0, "predicted_label": 0}]), "continent")
    assert report.loc[0, "reliability_label"] == "insufficient_sample"
    assert reliability_label(300) == "high_confidence"

