import pandas as pd

from src.features.build_feature_table import MODEL_FEATURE_COLUMNS
from src.models.train_result_model import select_feature_columns


def test_model_feature_columns_exclude_targets_and_scores() -> None:
    forbidden = {
        "result_label",
        "home_win",
        "draw",
        "away_win",
        "home_score",
        "away_score",
    }

    assert forbidden.isdisjoint(MODEL_FEATURE_COLUMNS)


def test_selected_feature_columns_do_not_include_targets() -> None:
    df = pd.DataFrame([{column: 0 for column in MODEL_FEATURE_COLUMNS}])
    df["result_label"] = 2
    df["home_score"] = 3
    df["away_score"] = 0
    df["date"] = "2024-01-01"

    selected = select_feature_columns(df)

    assert "result_label" not in selected
    assert "home_score" not in selected
    assert "away_score" not in selected
