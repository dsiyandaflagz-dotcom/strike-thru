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
    """Raised when an official API client is called without its environment key."""


@dataclass
class FootballDataOrgClient:
    """Official football-data.org API client shell.

    The client imports safely without an API key. Any request requires
    FOOTBALL_DATA_ORG_API_KEY, uses a local cache, and applies a simple rate-limit
    delay. No scraping is implemented.
    """

    api_key_env_var: str = "FOOTBALL_DATA_ORG_API_KEY"
    base_url: str = "https://api.football-data.org/v4"
    cache_dir: str | Path = "cache/football_data_org"
    rate_limit_seconds: float = 6.0

    def get_api_key(self) -> str:
        api_key = os.getenv(self.api_key_env_var)
        if not api_key:
            raise MissingAPIKeyError(
                f"{self.api_key_env_var} is required for football-data.org API access."
            )
        return api_key

    def _cache_path(self, endpoint: str, params: dict[str, Any] | None = None) -> Path:
        cache_root = Path(self.cache_dir)
        cache_root.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({"endpoint": endpoint, "params": params or {}}, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return cache_root / f"{digest}.json"

    def get(self, endpoint: str, params: dict[str, Any] | None = None, *, use_cache: bool = True) -> dict[str, Any]:
        api_key = self.get_api_key()
        cache_path = self._cache_path(endpoint, params)
        if use_cache and cache_path.exists():
            return json.loads(cache_path.read_text(encoding="utf-8"))

        time.sleep(max(self.rate_limit_seconds, 0.0))
        response = requests.get(
            f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}",
            headers={"X-Auth-Token": api_key},
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        cache_path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        return data

