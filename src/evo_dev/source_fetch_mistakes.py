from __future__ import annotations

SOURCE_FETCH_MISTAKE_ACTIONS = {
    "SOURCE_FETCH_FAILED": ["try alternate allowed source", "disable dependent feature with warning"],
    "SOURCE_RATE_LIMITED": ["increase cache TTL within limits", "increase backoff within rate limits"],
    "SOURCE_API_KEY_MISSING": ["disable source", "emit setup warning"],
    "SOURCE_LICENSE_BLOCKED": ["block source", "disable dependent features"],
    "SOURCE_MANUAL_ONLY": ["show manual instructions", "do not auto-fetch"],
    "AUTO_FETCH_ATTEMPTED_MANUAL_ONLY_SOURCE": ["kill candidate", "patch fetch policy"],
    "FORBIDDEN_FIELD_FETCHED": ["quarantine source run", "fail closed"],
    "FORBIDDEN_SOURCE_ATTEMPTED": ["block source", "fail closed"],
    "PROVENANCE_MISSING": ["reject affected features", "rerun provenance audit"],
    "RAW_CACHE_HASH_MISSING": ["reject cache file", "recompute or refetch safely"],
    "SOURCE_COVERAGE_TOO_LOW": ["adjust missing-data penalty", "raise coverage warning"],
    "SOURCE_STALENESS_HIGH": ["use stale-data warning", "trigger allowed refresh"],
    "NEWS_SOURCE_OVERWEIGHTED": ["lower source confidence weight", "require stronger evidence"],
    "FETCHED_DATA_USED_WITHOUT_AS_OF_DATE": ["kill candidate", "run no-leakage audit"],
    "TOP5_SOURCE_COVERAGE_GAP": ["try alternate allowed top-five source", "warn coverage gap"],
    "LIVE_DATA_STALE": ["lower live confidence", "mark feed stale"],
    "PRE_MATCH_CONTEXT_STALE": ["refresh allowed context", "lower confidence"],
    "LINEUP_REFRESH_FAILED": ["use missing-lineup warning", "do not invent lineups"],
    "FINAL_RESULT_CONFIRMATION_FAILED": ["delay memory update", "require final confirmation"],
    "SOURCE_RATE_LIMIT_BLOCKED": ["back off", "use cache if available"],
    "SOURCE_FETCH_FAILURE": ["try fallback allowed source", "record fetch failure"],
    "COMPETITION_MAPPING_AMBIGUOUS": ["flag mapping", "do not merge silently"],
    "LOW_CONFIDENCE_LIVE_UPDATE": ["lower live update confidence", "show warning"],
    "TOP5_LEAGUE_CONTEXT_UNDERPERFORMANCE": ["test league calibration", "report context gap"],
}


def source_mistake_actions(code: str) -> list[str]:
    return list(SOURCE_FETCH_MISTAKE_ACTIONS.get(code, ["record warning", "do not invent data"]))


def list_source_fetch_mistakes() -> dict[str, list[str]]:
    return {code: list(actions) for code, actions in SOURCE_FETCH_MISTAKE_ACTIONS.items()}

