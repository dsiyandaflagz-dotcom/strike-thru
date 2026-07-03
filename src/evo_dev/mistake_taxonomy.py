from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Mapping


class MistakeCode(str, Enum):
    UNDERPREDICTED_DRAW = "UNDERPREDICTED_DRAW"
    OVERCONFIDENT_FAVOURITE = "OVERCONFIDENT_FAVOURITE"
    LOW_DATA_TEAM_FAILURE = "LOW_DATA_TEAM_FAILURE"
    NEW_MANAGER_FAILURE = "NEW_MANAGER_FAILURE"
    NEUTRAL_VENUE_FAILURE = "NEUTRAL_VENUE_FAILURE"
    MISSING_LINEUP_OVERCONFIDENCE = "MISSING_LINEUP_OVERCONFIDENCE"
    INTERNATIONAL_FRIENDLY_FAILURE = "INTERNATIONAL_FRIENDLY_FAILURE"
    KNOCKOUT_MATCH_FAILURE = "KNOCKOUT_MATCH_FAILURE"
    NEWS_OVERREACTION = "NEWS_OVERREACTION"
    PLAYER_MAPPING_UNCERTAINTY = "PLAYER_MAPPING_UNCERTAINTY"
    PLAYER_VALUE_OVERFIT = "PLAYER_VALUE_OVERFIT"
    PLAYER_ELO_SMALL_SAMPLE = "PLAYER_ELO_SMALL_SAMPLE"
    PASSING_DATA_MISSING_BUT_USED = "PASSING_DATA_MISSING_BUT_USED"
    LINE_BREAKING_PROXY_OVERWEIGHTED = "LINE_BREAKING_PROXY_OVERWEIGHTED"
    PLAYER_MAPPING_AMBIGUOUS = "PLAYER_MAPPING_AMBIGUOUS"
    MOMENTUM_OVERFIT = "MOMENTUM_OVERFIT"
    LIVE_EVENT_LEAKAGE_RISK = "LIVE_EVENT_LEAKAGE_RISK"
    EVENT_COVERAGE_TOO_LOW = "EVENT_COVERAGE_TOO_LOW"
    GAME_STATE_FEATURE_MISSING = "GAME_STATE_FEATURE_MISSING"
    SOURCE_FETCH_FAILED = "SOURCE_FETCH_FAILED"
    SOURCE_RATE_LIMITED = "SOURCE_RATE_LIMITED"
    SOURCE_API_KEY_MISSING = "SOURCE_API_KEY_MISSING"
    SOURCE_LICENSE_BLOCKED = "SOURCE_LICENSE_BLOCKED"
    SOURCE_MANUAL_ONLY = "SOURCE_MANUAL_ONLY"
    AUTO_FETCH_ATTEMPTED_MANUAL_ONLY_SOURCE = "AUTO_FETCH_ATTEMPTED_MANUAL_ONLY_SOURCE"
    FORBIDDEN_FIELD_FETCHED = "FORBIDDEN_FIELD_FETCHED"
    FORBIDDEN_SOURCE_ATTEMPTED = "FORBIDDEN_SOURCE_ATTEMPTED"
    PROVENANCE_MISSING = "PROVENANCE_MISSING"
    RAW_CACHE_HASH_MISSING = "RAW_CACHE_HASH_MISSING"
    SOURCE_COVERAGE_TOO_LOW = "SOURCE_COVERAGE_TOO_LOW"
    SOURCE_STALENESS_HIGH = "SOURCE_STALENESS_HIGH"
    NEWS_SOURCE_OVERWEIGHTED = "NEWS_SOURCE_OVERWEIGHTED"
    FETCHED_DATA_USED_WITHOUT_AS_OF_DATE = "FETCHED_DATA_USED_WITHOUT_AS_OF_DATE"
    TOP5_SOURCE_COVERAGE_GAP = "TOP5_SOURCE_COVERAGE_GAP"
    LIVE_DATA_STALE = "LIVE_DATA_STALE"
    PRE_MATCH_CONTEXT_STALE = "PRE_MATCH_CONTEXT_STALE"
    LINEUP_REFRESH_FAILED = "LINEUP_REFRESH_FAILED"
    FINAL_RESULT_CONFIRMATION_FAILED = "FINAL_RESULT_CONFIRMATION_FAILED"
    SOURCE_RATE_LIMIT_BLOCKED = "SOURCE_RATE_LIMIT_BLOCKED"
    SOURCE_FETCH_FAILURE = "SOURCE_FETCH_FAILURE"
    COMPETITION_MAPPING_AMBIGUOUS = "COMPETITION_MAPPING_AMBIGUOUS"
    LOW_CONFIDENCE_LIVE_UPDATE = "LOW_CONFIDENCE_LIVE_UPDATE"
    TOP5_LEAGUE_CONTEXT_UNDERPERFORMANCE = "TOP5_LEAGUE_CONTEXT_UNDERPERFORMANCE"
    CALIBRATION_COLLAPSE = "CALIBRATION_COLLAPSE"
    LEAKAGE_SUSPECTED = "LEAKAGE_SUSPECTED"


@dataclass(frozen=True)
class MistakeDefinition:
    code: MistakeCode
    description: str
    allowed_actions: tuple[str, ...]
    allowed_mutation_targets: tuple[str, ...]
    kill_candidate: bool = False

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["code"] = self.code.value
        return payload


TAXONOMY: dict[MistakeCode, MistakeDefinition] = {
    MistakeCode.UNDERPREDICTED_DRAW: MistakeDefinition(
        MistakeCode.UNDERPREDICTED_DRAW,
        "Actual draws received too little probability.",
        ("test draw correction", "increase draw prior", "test competition-specific draw calibration"),
        ("draw_correction_settings", "calibration_method"),
    ),
    MistakeCode.OVERCONFIDENT_FAVOURITE: MistakeDefinition(
        MistakeCode.OVERCONFIDENT_FAVOURITE,
        "Favourite probability was too concentrated and failed.",
        ("reduce confidence", "adjust calibration", "increase upset-risk penalty"),
        ("calibration_method", "missing_data_penalty_settings", "model_hyperparameters"),
    ),
    MistakeCode.LOW_DATA_TEAM_FAILURE: MistakeDefinition(
        MistakeCode.LOW_DATA_TEAM_FAILURE,
        "Low data coverage teams are failing disproportionately.",
        ("increase missing-data penalty", "test stronger neutral defaults"),
        ("missing_data_penalty_settings", "rolling_form_settings"),
    ),
    MistakeCode.NEW_MANAGER_FAILURE: MistakeDefinition(
        MistakeCode.NEW_MANAGER_FAILURE,
        "Recent manager changes are associated with failures.",
        ("mutate manager-change windows", "test first-3, first-5, first-10 match windows", "test bounce vs settling-period weights"),
        ("manager_change_settings",),
    ),
    MistakeCode.NEUTRAL_VENUE_FAILURE: MistakeDefinition(
        MistakeCode.NEUTRAL_VENUE_FAILURE,
        "Neutral venue cases are miscalibrated.",
        ("adjust venue feature weight", "test neutral home-advantage setting"),
        ("team_elo_settings", "feature_group_switches"),
    ),
    MistakeCode.MISSING_LINEUP_OVERCONFIDENCE: MistakeDefinition(
        MistakeCode.MISSING_LINEUP_OVERCONFIDENCE,
        "Missing lineup data coincides with overconfidence.",
        ("increase missing-data penalty", "keep lineup module disabled until real data exists"),
        ("missing_data_penalty_settings", "feature_group_switches"),
    ),
    MistakeCode.INTERNATIONAL_FRIENDLY_FAILURE: MistakeDefinition(
        MistakeCode.INTERNATIONAL_FRIENDLY_FAILURE,
        "International friendly matches are failing.",
        ("test competition-specific calibration", "lower friendly competition weight"),
        ("team_elo_settings", "calibration_method"),
    ),
    MistakeCode.KNOCKOUT_MATCH_FAILURE: MistakeDefinition(
        MistakeCode.KNOCKOUT_MATCH_FAILURE,
        "Knockout matches are failing.",
        ("test knockout competition weight", "test draw correction for knockout context"),
        ("team_elo_settings", "draw_correction_settings"),
    ),
    MistakeCode.NEWS_OVERREACTION: MistakeDefinition(
        MistakeCode.NEWS_OVERREACTION,
        "News/context feature appears over-weighted.",
        ("reduce context expression weight", "require stronger evidence threshold"),
        ("context_expression_rules", "missing_data_penalty_settings"),
    ),
    MistakeCode.PLAYER_MAPPING_UNCERTAINTY: MistakeDefinition(
        MistakeCode.PLAYER_MAPPING_UNCERTAINTY,
        "Player mapping uncertainty is present.",
        ("disable player-value effects", "require unambiguous canonical IDs"),
        ("feature_group_switches", "missing_data_penalty_settings"),
    ),
    MistakeCode.PLAYER_VALUE_OVERFIT: MistakeDefinition(
        MistakeCode.PLAYER_VALUE_OVERFIT,
        "Player-value features improved narrow samples but failed validation robustness.",
        ("reduce player-value weight", "increase minimum sample threshold", "run player feature ablation"),
        ("feature_group_switches", "missing_data_penalty_settings", "model_hyperparameters"),
    ),
    MistakeCode.PLAYER_ELO_SMALL_SAMPLE: MistakeDefinition(
        MistakeCode.PLAYER_ELO_SMALL_SAMPLE,
        "Player Elo is being over-read for low-minute or tiny-sample players.",
        ("increase player Elo confidence threshold", "reduce small-sample Elo weight", "require more minutes"),
        ("feature_group_switches", "missing_data_penalty_settings"),
    ),
    MistakeCode.PASSING_DATA_MISSING_BUT_USED: MistakeDefinition(
        MistakeCode.PASSING_DATA_MISSING_BUT_USED,
        "Passing-derived features were used without event-level pass provenance.",
        ("disable passing features", "run provenance audit", "quarantine passing feature group"),
        ("feature_group_switches",),
    ),
    MistakeCode.LINE_BREAKING_PROXY_OVERWEIGHTED: MistakeDefinition(
        MistakeCode.LINE_BREAKING_PROXY_OVERWEIGHTED,
        "Low-confidence line-breaking proxy appears overweighted.",
        ("reduce proxy line-breaking weight", "require positional context for high confidence", "run line-breaking ablation"),
        ("feature_group_switches", "model_hyperparameters"),
    ),
    MistakeCode.PLAYER_MAPPING_AMBIGUOUS: MistakeDefinition(
        MistakeCode.PLAYER_MAPPING_AMBIGUOUS,
        "Ambiguous player mappings are present in player features.",
        ("disable affected player features", "require canonical player IDs", "write unresolved mapping report"),
        ("feature_group_switches", "missing_data_penalty_settings"),
    ),
    MistakeCode.MOMENTUM_OVERFIT: MistakeDefinition(
        MistakeCode.MOMENTUM_OVERFIT,
        "Momentum features helped narrow samples but failed chronological robustness.",
        ("reduce momentum weight", "increase event coverage threshold", "run momentum ablation"),
        ("feature_group_switches", "model_hyperparameters", "missing_data_penalty_settings"),
    ),
    MistakeCode.LIVE_EVENT_LEAKAGE_RISK: MistakeDefinition(
        MistakeCode.LIVE_EVENT_LEAKAGE_RISK,
        "Live event windows may include events after the prediction minute.",
        ("kill candidate", "run live no-leakage audit", "quarantine live momentum feature group"),
        tuple(),
        kill_candidate=True,
    ),
    MistakeCode.EVENT_COVERAGE_TOO_LOW: MistakeDefinition(
        MistakeCode.EVENT_COVERAGE_TOO_LOW,
        "Event coverage is too low for reliable momentum features.",
        ("disable momentum features", "increase missing-data penalty", "require coverage audit"),
        ("feature_group_switches", "missing_data_penalty_settings"),
    ),
    MistakeCode.GAME_STATE_FEATURE_MISSING: MistakeDefinition(
        MistakeCode.GAME_STATE_FEATURE_MISSING,
        "Game-state fields are missing and must not be imputed as real events.",
        ("disable affected game-state features", "emit missing-data warning", "run feature coverage report"),
        ("feature_group_switches", "missing_data_penalty_settings"),
    ),
    MistakeCode.CALIBRATION_COLLAPSE: MistakeDefinition(
        MistakeCode.CALIBRATION_COLLAPSE,
        "Probability calibration has collapsed.",
        ("adjust calibration", "reduce confidence", "rerun calibration audit"),
        ("calibration_method", "model_hyperparameters"),
    ),
    MistakeCode.LEAKAGE_SUSPECTED: MistakeDefinition(
        MistakeCode.LEAKAGE_SUSPECTED,
        "Potential leakage detected.",
        ("kill candidate", "quarantine feature group", "run no-leakage audit"),
        tuple(),
        kill_candidate=True,
    ),
}

for _code, _description, _actions, _targets, _kill in [
    (MistakeCode.SOURCE_FETCH_FAILED, "Configured source fetch failed.", ("try alternate allowed source", "disable dependent feature with warning"), ("source_priority_order", "missing_source_uncertainty_penalty"), False),
    (MistakeCode.SOURCE_RATE_LIMITED, "Source rate limit blocked fetch.", ("increase cache TTL within limits", "increase backoff within rate limits"), ("cache_ttl_hours", "retry_backoff_settings"), False),
    (MistakeCode.SOURCE_API_KEY_MISSING, "Source requires an environment API key that is not configured.", ("disable source", "emit setup warning"), ("enabled_safe_sources_by_context", "manual_source_warning_severity"), False),
    (MistakeCode.SOURCE_LICENSE_BLOCKED, "Source licence or terms block automated usage.", ("block source", "disable dependent features"), tuple(), True),
    (MistakeCode.SOURCE_MANUAL_ONLY, "Source requires manual files and cannot be auto-fetched.", ("show manual instructions", "do not auto-fetch"), ("manual_source_warning_severity",), False),
    (MistakeCode.AUTO_FETCH_ATTEMPTED_MANUAL_ONLY_SOURCE, "Auto-fetch attempted a manual-only source.", ("kill candidate", "patch fetch policy"), tuple(), True),
    (MistakeCode.FORBIDDEN_FIELD_FETCHED, "Forbidden field was fetched or attempted.", ("quarantine source run", "fail closed"), tuple(), True),
    (MistakeCode.FORBIDDEN_SOURCE_ATTEMPTED, "Forbidden source was attempted.", ("block source", "fail closed"), tuple(), True),
    (MistakeCode.PROVENANCE_MISSING, "Fetched or feature data is missing provenance.", ("reject affected features", "rerun provenance audit"), tuple(), True),
    (MistakeCode.RAW_CACHE_HASH_MISSING, "Raw cache file is missing a hash.", ("reject cache file", "recompute or refetch safely"), tuple(), True),
    (MistakeCode.SOURCE_COVERAGE_TOO_LOW, "Source coverage is too low for reliable features.", ("adjust missing-data penalty", "raise coverage warning"), ("coverage_penalty_weights", "missing_source_uncertainty_penalty"), False),
    (MistakeCode.SOURCE_STALENESS_HIGH, "Source cache or feed is stale.", ("use stale-data warning", "trigger allowed refresh"), ("stale_cache_warning_thresholds", "cache_ttl_hours"), False),
    (MistakeCode.NEWS_SOURCE_OVERWEIGHTED, "News source appears overweighted.", ("lower source confidence weight", "require stronger evidence"), ("source_confidence_weights",), False),
    (MistakeCode.FETCHED_DATA_USED_WITHOUT_AS_OF_DATE, "Fetched data lacks as-of-date safety.", ("kill candidate", "run no-leakage audit"), tuple(), True),
    (MistakeCode.TOP5_SOURCE_COVERAGE_GAP, "Top-five league source coverage gap.", ("try alternate allowed top-five source", "warn coverage gap"), ("source_priority_order", "coverage_penalty_weights"), False),
    (MistakeCode.LIVE_DATA_STALE, "Live feed is stale.", ("lower live confidence", "mark feed stale"), ("polling_intervals", "stale_cache_warning_thresholds"), False),
    (MistakeCode.PRE_MATCH_CONTEXT_STALE, "Pre-match context is stale.", ("refresh allowed context", "lower confidence"), ("cache_ttl_hours", "stale_cache_warning_thresholds"), False),
    (MistakeCode.LINEUP_REFRESH_FAILED, "Lineup refresh failed.", ("use missing-lineup warning", "do not invent lineups"), ("missing_source_uncertainty_penalty",), False),
    (MistakeCode.FINAL_RESULT_CONFIRMATION_FAILED, "Final result confirmation failed.", ("delay memory update", "require final confirmation"), tuple(), True),
    (MistakeCode.SOURCE_RATE_LIMIT_BLOCKED, "Source fetch blocked by rate limit.", ("back off", "use cache if available"), ("retry_backoff_settings", "cache_ttl_hours"), False),
    (MistakeCode.SOURCE_FETCH_FAILURE, "Top-five tracking source fetch failure.", ("try fallback allowed source", "record fetch failure"), ("source_priority_order",), False),
    (MistakeCode.COMPETITION_MAPPING_AMBIGUOUS, "Competition mapping is ambiguous.", ("flag mapping", "do not merge silently"), tuple(), True),
    (MistakeCode.LOW_CONFIDENCE_LIVE_UPDATE, "Live update is low confidence.", ("lower live update confidence", "show warning"), ("missing_source_uncertainty_penalty",), False),
    (MistakeCode.TOP5_LEAGUE_CONTEXT_UNDERPERFORMANCE, "Top-five league context underperformed.", ("test league calibration", "report context gap"), ("league_specific_calibration", "league_specific_draw_calibration"), False),
]:
    TAXONOMY[_code] = MistakeDefinition(_code, _description, _actions, _targets, _kill)


def list_mistake_definitions() -> list[dict[str, Any]]:
    return [TAXONOMY[code].to_dict() for code in MistakeCode]


def get_mistake_definition(code: str | MistakeCode) -> MistakeDefinition:
    mistake_code = MistakeCode(code)
    return TAXONOMY[mistake_code]


def classify_error_analysis(error_report: Mapping[str, Any]) -> list[MistakeCode]:
    """Convert error-analysis output into mistake codes without inventing signals."""
    codes: list[MistakeCode] = []
    draw_quality = error_report.get("draw_quality", {}) or {}
    if int(draw_quality.get("underpredicted_draws", 0) or 0) > 0:
        codes.append(MistakeCode.UNDERPREDICTED_DRAW)

    if error_report.get("overconfident_favourites"):
        codes.append(MistakeCode.OVERCONFIDENT_FAVOURITE)

    low_data = error_report.get("low_data_international_failures", {}) or {}
    if int(low_data.get("rows", 0) or 0) > 0:
        codes.append(MistakeCode.LOW_DATA_TEAM_FAILURE)

    manager = error_report.get("manager_change_failures", {}) or {}
    if int(manager.get("rows", 0) or 0) > 0:
        codes.append(MistakeCode.NEW_MANAGER_FAILURE)

    venue = error_report.get("failures_by_home_away_neutral", {}) or {}
    if "neutral" in venue and int((venue["neutral"] or {}).get("rows", 0) or 0) > 0:
        codes.append(MistakeCode.NEUTRAL_VENUE_FAILURE)

    overall = error_report.get("overall", {}) or {}
    if float(overall.get("log_loss", 0.0) or 0.0) > 2.5:
        codes.append(MistakeCode.CALIBRATION_COLLAPSE)

    if any("leakage" in str(warning).lower() for warning in error_report.get("warnings", []) or []):
        codes.append(MistakeCode.LEAKAGE_SUSPECTED)
    if any("live event" in str(warning).lower() for warning in error_report.get("warnings", []) or []):
        codes.append(MistakeCode.LIVE_EVENT_LEAKAGE_RISK)
    if int((error_report.get("event_coverage", {}) or {}).get("low_coverage_rows", 0) or 0) > 0:
        codes.append(MistakeCode.EVENT_COVERAGE_TOO_LOW)
    if int((error_report.get("game_state", {}) or {}).get("missing_features", 0) or 0) > 0:
        codes.append(MistakeCode.GAME_STATE_FEATURE_MISSING)
    if error_report.get("momentum_overfit"):
        codes.append(MistakeCode.MOMENTUM_OVERFIT)

    return sorted(set(codes), key=lambda code: code.value)
