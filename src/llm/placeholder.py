"""Safe placeholder for future LLM explanations.

The LLM layer is disabled by default. Real implementation requires configured
environment variables and must only summarize or explain model outputs.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "llm",
        "enabled": False,
        "fallback_mode": "rule_based",
        "missing_data_warning": "LLM explanations require an enabled provider and environment-based API key.",
        "required_data": ["model_output", "feature_summary", "api_key_env_var"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
