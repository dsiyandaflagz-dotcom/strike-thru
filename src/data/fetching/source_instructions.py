from __future__ import annotations

from typing import Any, Mapping

from .fetch_policy import normalize_source_config, validate_fetch_allowed


def manual_source_instructions(source_name: str, source_config: Mapping[str, Any]) -> dict[str, Any]:
    config = normalize_source_config(source_name, source_config)
    policy = validate_fetch_allowed(config)
    raw_path = config.get("raw_path") or config.get("raw_cache_path") or f"data/raw/{source_name}"
    return {
        "source_name": source_name,
        "access_mode": config.get("access_mode"),
        "auto_fetch_allowed": bool(config.get("auto_fetch_allowed", False)),
        "manual_download_required": bool(config.get("manual_download_required", False)),
        "instructions": policy.manual_instructions or [
            f"Use only files you are allowed to use from {source_name}.",
            f"Place files under {raw_path}.",
            f"Validate with: python -m src.cli.validate_source_files --source {source_name}",
        ],
        "warnings": policy.warnings + ([] if policy.allowed else [policy.reason]),
    }

