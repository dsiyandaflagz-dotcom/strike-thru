"""Safe placeholder for future Evo-Devo system improvement.

Evo-Devo is a system-improvement layer, not a predictor. It must not directly
change match probabilities.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "evo_devo",
        "enabled": False,
        "may_change_probabilities": False,
        "missing_data_warning": "Evo-Devo requires validation reports and phase-gate evidence.",
        "required_data": ["validation_reports", "phase_gate_results", "model_comparisons"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
