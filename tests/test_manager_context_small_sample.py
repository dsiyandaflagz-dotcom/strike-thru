import pandas as pd

from src.features.manager_context import manager_profile


def test_manager_context_small_sample() -> None:
    profile = manager_profile(pd.DataFrame([{"date": "2026-01-01"}]), "2026-07-02")
    assert profile["confidence_label"] == "low"
    assert "small sample" in profile["small_sample_warning"].lower()

