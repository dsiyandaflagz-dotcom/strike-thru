from pathlib import Path

from src.dashboard.page_modules.predict import PREDICT_MODES


def test_custom_match_is_secondary_mode_only() -> None:
    assert PREDICT_MODES == ["Select from fixtures", "Build custom match"]
    source = Path("src/dashboard/pages/predict.py").read_text(encoding="utf-8")
    assert source.index("Build custom match") < source.index("Home team")


