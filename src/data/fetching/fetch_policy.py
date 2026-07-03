from __future__ import annotations

from dataclasses import dataclass, field
import os
from typing import Any, Mapping


FORBIDDEN_TOKENS = {
    "bet",
    "betting",
    "odds",
    "bookmaker",
    "bookmakers",
    "market",
    "wager",
    "stake",
    "profit",
    "tip",
    "tips",
    "prediction",
    "predictions",
    "provider_prediction",
}

ACCESS_MODES = {
    "automatic_api",
    "automatic_static_file",
    "automatic_git_clone",
    "manual_download",
    "manual_csv",
    "blocked",
    "optional_dependency",
}


@dataclass(frozen=True)
class FetchPolicyResult:
    allowed: bool
    source_name: str
    reason: str
    warnings: list[str] = field(default_factory=list)
    manual_instructions: list[str] = field(default_factory=list)


def normalize_source_config(source_name: str, source_config: Mapping[str, Any]) -> dict[str, Any]:
    config = dict(source_config or {})
    config.setdefault("name", source_name)
    config.setdefault("enabled", True)
    config.setdefault("access_mode", "blocked")
    config.setdefault("auto_fetch_allowed", False)
    config.setdefault("manual_download_required", config["access_mode"] in {"manual_download", "manual_csv"})
    config.setdefault("requires_api_key", False)
    config.setdefault("api_key_env_var", "")
    config.setdefault("rate_limit_policy", {"requests_per_minute": 10, "backoff_seconds": 60})
    config.setdefault("cache_ttl_hours", 24)
    config.setdefault("allowed_data_layers", [])
    config.setdefault("forbidden_fields", list(FORBIDDEN_TOKENS))
    config.setdefault("fetch_status", "not_attempted")
    config.setdefault("raw_cache_path", f"data/raw/{source_name}")
    config.setdefault("licence_or_usage_notes", config.get("license_or_usage_notes", "Configured source policy required."))
    return config


def validate_fetch_allowed(source_config: Mapping[str, Any], *, env: Mapping[str, str] | None = None) -> FetchPolicyResult:
    config = normalize_source_config(str(source_config.get("name", source_config.get("source_id", "unknown"))), source_config)
    source_name = str(config["name"])
    env = env or os.environ
    warnings: list[str] = []

    if not bool(config.get("enabled", True)):
        return FetchPolicyResult(False, source_name, "Source is disabled.", ["Source disabled by configuration."])

    access_mode = str(config.get("access_mode", "blocked"))
    if access_mode not in ACCESS_MODES:
        return FetchPolicyResult(False, source_name, "Source access mode is unclear; failing closed.", ["Unrecognized access mode."])

    if access_mode == "blocked" or bool(config.get("is_blocked", False)):
        return FetchPolicyResult(False, source_name, str(config.get("blocked_reason") or "Source is blocked by policy."), ["Blocked source."])

    if _contains_forbidden(source_name) or _contains_forbidden(config.get("source_url", "")):
        return FetchPolicyResult(False, source_name, "Forbidden source or endpoint token detected.", ["Forbidden source blocked."])

    forbidden_fields = [str(field).lower() for field in config.get("forbidden_fields", []) or []]
    allowed_layers = [str(layer).lower() for layer in config.get("allowed_data_layers", []) or []]
    if any(_contains_forbidden(layer) for layer in allowed_layers):
        return FetchPolicyResult(False, source_name, "Forbidden data layer requested.", ["Forbidden data layer blocked."])
    if any(token in forbidden_fields for token in FORBIDDEN_TOKENS):
        warnings.append("Forbidden fields will be rejected before storage.")

    if access_mode in {"manual_download", "manual_csv", "optional_dependency"} or bool(config.get("manual_download_required", False)):
        instructions = [
            f"Place permitted source files under {config.get('raw_path') or config.get('raw_cache_path')}.",
            f"Validate with: python -m src.cli.validate_source_files --source {source_name}",
        ]
        return FetchPolicyResult(False, source_name, "Source requires manual files or optional dependency.", warnings, instructions)

    if not bool(config.get("auto_fetch_allowed", False)):
        return FetchPolicyResult(False, source_name, "Auto-fetch is not allowed for this source.", warnings)

    if bool(config.get("requires_api_key", False)):
        env_var = str(config.get("api_key_env_var") or "")
        if not env_var:
            return FetchPolicyResult(False, source_name, "API key source has no environment variable configured.", ["API key env var missing."])
        if not env.get(env_var):
            return FetchPolicyResult(False, source_name, f"Missing required API key environment variable: {env_var}.", [f"Set {env_var} to enable this source."])

    notes = str(config.get("licence_or_usage_notes", "") or config.get("license_or_usage_notes", ""))
    if not notes or "unknown" in notes.lower() or "unclear" in notes.lower():
        return FetchPolicyResult(False, source_name, "Licence or usage terms are unclear; failing closed.", ["Licence/usage notes required."])

    return FetchPolicyResult(True, source_name, "Fetch allowed by configured source policy.", warnings)


def reject_forbidden_fields(record: Mapping[str, Any], forbidden_fields: list[str] | None = None) -> dict[str, Any]:
    forbidden = {field.lower() for field in (forbidden_fields or [])}.union(FORBIDDEN_TOKENS)
    cleaned: dict[str, Any] = {}
    for key, value in dict(record).items():
        lowered = str(key).lower()
        if any(token in lowered for token in forbidden):
            continue
        cleaned[key] = value
    return cleaned


def _contains_forbidden(value: Any) -> bool:
    lowered = str(value).lower()
    return any(token in lowered for token in FORBIDDEN_TOKENS)

