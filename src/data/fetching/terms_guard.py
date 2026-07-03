from __future__ import annotations

from typing import Any, Mapping

from .fetch_policy import FetchPolicyResult, validate_fetch_allowed


def check_terms_and_access(source_config: Mapping[str, Any]) -> FetchPolicyResult:
    """Fail closed for unclear terms, blocked sources, manual sources, or missing API keys."""
    return validate_fetch_allowed(source_config)

