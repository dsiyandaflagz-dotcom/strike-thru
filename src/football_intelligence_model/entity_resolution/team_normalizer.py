from __future__ import annotations

import re
from typing import Dict


class TeamNormalizer:
    """Normalize team names using a lightweight, transparent approach."""

    def __init__(self) -> None:
        self._aliases: Dict[str, str] = {}

    def add_alias(self, canonical_name: str, alias: str) -> None:
        self._aliases[alias.lower()] = canonical_name

    def normalize(self, team_name: str) -> str:
        raw = (team_name or "").strip()
        if not raw:
            return ""
        key = re.sub(r"[^a-z0-9]+", "", raw.lower())
        if key in self._aliases:
            return self._aliases[key]
        return raw.title()
