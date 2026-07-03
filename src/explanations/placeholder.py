"""Safe placeholder for future advanced explanations.

Real implementation requires stable model outputs, feature importance, and
validation. This placeholder returns a conservative rule-based warning.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "explanations",
        "enabled": False,
        "neutral_value": "Explanation limited to available pre-match features.",
        "missing_data_warning": "Advanced explanations require validated features and model outputs.",
        "required_data": ["feature_rows", "model_predictions", "validated_explanation_rules"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
