"""Safe placeholder for practical Evo-Dev system improvement.

Evo-Dev may improve system configuration after validation, but it must not
directly predict matches or mutate protected hubs.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "evo_dev",
        "enabled": False,
        "role": "system_improvement_only",
        "may_predict_matches_directly": False,
        "may_change_probabilities": False,
        "missing_data_warning": "Evo-Dev requires validation reports, phase gates, and protected-hub rules.",
        "required_data": ["validation_reports", "phase_gates", "model_registry"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
