"""Safe placeholder for future API service.

Real implementation requires stable prediction commands, schemas, and
authentication decisions. This placeholder exposes no network service.
"""

from __future__ import annotations

import pandas as pd


def get_placeholder_status() -> dict[str, object]:
    return {
        "module": "api",
        "enabled": False,
        "neutral_value": None,
        "missing_data_warning": "API requires stable prediction interfaces and request schemas.",
        "required_data": ["prediction_cli", "pydantic_schemas", "deployment_config"],
    }


def get_placeholder_frame() -> pd.DataFrame:
    return pd.DataFrame([get_placeholder_status()])
