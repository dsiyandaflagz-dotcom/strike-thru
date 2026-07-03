from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any

import requests


class MissingAPIKeyError(RuntimeError):
    """Raised when API-Football is called without its environment key."""


FORBIDDEN_ENDPOINT_TOKENS = {
    "odds",
    "bookmaker",
    "bookmakers",
    "predictions",
    "prediction",
    "bets",
    "betting",
}


@dataclass
class APIFootballClient:
    """Official API-Football client shell with blocked prediction/market endpoints.

    The client imports safely without an API key. Calls require API_FOOTBALL_API_KEY,
    use local cache files, and reject forbidden endpoints before any request.
    """

    api_key_env_var: str = "API_FOOTBALL_API_KEY"
    base_url: str = "https://v3.football.api-sports.io"
    cache_dir: str | Path = "cache/api_football"
    rate_limit_seconds: float = 1.0

    def get_api_key(self) -> str:
        api_key = os.getenv(self.api_key_env_var)
        if not api_key:
            raise MissingAPIKeyError(f"{self.api_key_env_var} is required for API-Football access.")
        return api_key

    def validate_endpoint_allowed(self, endpoint: str) -> None:
        normalized = endpoint.strip().lower().replace("_", "-")
        tokens = {part for part in normalized.replace("?", "/").replace("&", "/").split("/") if part}
        compact = normalized.replace("-", "").replace("/", "")
        for forbidden in FORBIDDEN_ENDPOINT_TOKENS:
            if forbidden in tokens or forbidden.replace("_", "") in compact:
                raise ValueError(f"API-Football endpoint is forbidden by project rules: {endpoint}")

    def _cache_path(self, endpoint: str, params: dict[str, Any] | None = None) -> Path:
        cache_root = Path(self.cache_dir)
        cache_root.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({"endpoint": endpoint, "params": params or {}}, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return cache_root / f"{digest}.json"

    def get(self, endpoint: str, params: dict[str, Any] | None = None, *, use_cache: bool = True) -> dict[str, Any]:
        self.validate_endpoint_allowed(endpoint)
        api_key = self.get_api_key()
        cache_path = self._cache_path(endpoint, params)
        if use_cache and cache_path.exists():
            return json.loads(cache_path.read_text(encoding="utf-8"))

        time.sleep(max(self.rate_limit_seconds, 0.0))
        response = requests.get(
            f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}",
            headers={"x-apisports-key": api_key},
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        cache_path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        return data

