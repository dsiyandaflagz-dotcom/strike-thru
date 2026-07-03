from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.database.db import get_connection
from src.database.schema import create_schema

from .source_registry import sources_for_feature_group


FEATURE_GROUPS = [
    "match_results", "fixtures", "standings", "team_identity", "competition_context",
    "continent_confederation_context", "elo_strength", "external_rankings", "lineups",
    "substitutions", "player_identity", "player_positions", "player_minutes", "events",
    "passes", "pass_networks", "shots", "xg", "fouls_cards_aggression", "pressures_duels",
    "tracking", "positional_freeze_frame", "tactical_shape", "player_chemistry",
    "manager_context", "transfer_context", "squad_context", "news_context",
    "injury_suspension_context", "financial_proxy_context", "current_year_context",
]


@dataclass(frozen=True)
class FeatureProvenanceRecord:
    feature_name: str
    feature_group: str
    raw_data_type: str
    source_id: str
    source_record_reference: str
    is_raw: bool
    is_derived: bool
    derivation_description: str
    as_of_date_rule: str
    known_before_match_required: bool
    coverage_required: str
    confidence_label: str
    leakage_risk_level: str
    fallback_behavior: str
    disabled_if_missing: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def base_feature_provenance_catalog() -> list[FeatureProvenanceRecord]:
    records: list[FeatureProvenanceRecord] = []
    for group in FEATURE_GROUPS:
        sources = sources_for_feature_group(group)
        source_id = sources[0].source_id if sources else "manual_csv"
        records.append(FeatureProvenanceRecord(
            feature_name=f"{group}_availability",
            feature_group=group,
            raw_data_type=group,
            source_id=source_id,
            source_record_reference="source_registry",
            is_raw=False,
            is_derived=True,
            derivation_description=f"Availability/provenance flag for {group}.",
            as_of_date_rule="must be known before match; if kickoff unknown use previous calendar day",
            known_before_match_required=True,
            coverage_required="partial_or_available",
            confidence_label="medium" if sources else "low",
            leakage_risk_level="low",
            fallback_behavior="disable_or_downgrade_with_warning",
            disabled_if_missing=True,
        ))
    records.extend(passing_feature_provenance())
    records.extend(positional_feature_provenance())
    return _dedupe(records)


def passing_feature_provenance() -> list[FeatureProvenanceRecord]:
    raw_source = "statsbomb_open_data"
    raw_features = ["raw_pass_event", "passer", "recipient", "pass_start_x", "pass_start_y", "pass_end_x", "pass_end_y", "pass_outcome"]
    derived = ["pass_length", "pass_angle", "pass_direction", "progressive_pass", "backward_pass", "lateral_pass", "final_third_entry", "pass_network_edge", "player_pass_preference"]
    records = [
        FeatureProvenanceRecord(feature, "passes", "event_level_pass", raw_source, "provider_event_id", True, False, "Raw pass field from event provider.", "event timestamp must be before live minute or pre-match disabled", True, "event_level_pass_data", "high", "mode_dependent", "disable passing features if event-level pass data missing", True)
        for feature in raw_features
    ]
    records.extend(
        FeatureProvenanceRecord(feature, "passes" if feature != "pass_network_edge" else "pass_networks", "event_level_pass", raw_source, "provider_event_id", False, True, "Derived from raw pass coordinates and outcome.", "derived only from available event rows; pre-match disabled unless historical aggregate", True, "event_level_pass_data", "medium", "mode_dependent", "disable or downgrade with warning", True)
        for feature in derived
    )
    records.append(FeatureProvenanceRecord("line_breaking_pass", "passes", "event_or_tracking_pass", "statsbomb_open_data", "provider_event_id", False, True, "High confidence requires 360/tracking; event-only coordinates are lower-confidence proxy.", "derived only from known event/tracking frame", True, "positional_or_tracking_data", "low_if_event_only", "mode_dependent", "proxy_low_confidence_without_tracking", True))
    records.append(FeatureProvenanceRecord("chemistry_from_pass_network", "player_chemistry", "event_level_pass", "statsbomb_open_data", "provider_event_id", False, True, "Future chemistry from pass network edges; disabled without sufficient pass data.", "historical-only before prediction date", True, "event_level_pass_data", "low", "medium", "disable if pass network unavailable", True))
    return records


def positional_feature_provenance() -> list[FeatureProvenanceRecord]:
    tracking_raw = ["player_x", "player_y", "ball_x", "ball_y", "frame_time", "freeze_frame_visible_players"]
    derived = ["tracking_velocity", "tracking_acceleration", "team_shape", "average_position", "defensive_line_height", "compactness", "spacing", "pitch_control_proxy"]
    records = [
        FeatureProvenanceRecord(feature, "tracking" if "frame" not in feature else "positional_freeze_frame", "tracking_or_360", "metrica_sample_tracking_data", "frame_id", True, False, "Raw positional/tracking coordinate; never invented.", "frame must be known by live minute; pre-match disabled unless historical aggregate", True, "tracking_or_360_data", "high_if_tracking_available", "mode_dependent", "disable positional features if unavailable", True)
        for feature in tracking_raw
    ]
    records.extend(
        FeatureProvenanceRecord(feature, "tactical_shape" if feature not in {"average_position"} else "player_positions", "tracking_or_event_proxy", "metrica_sample_tracking_data", "frame_id", False, True, "Derived from tracking/360 when available; event-derived average positions are lower confidence.", "derived only from available historical frames/events", True, "tracking_or_360_data", "low_if_event_derived", "mode_dependent", "disable or label event-derived proxy", True)
        for feature in derived
    )
    return records


def provenance_for_feature(feature_name: str) -> FeatureProvenanceRecord:
    for record in base_feature_provenance_catalog():
        if record.feature_name == feature_name:
            return record
    raise ValueError(f"No provenance declared for feature: {feature_name}")


def missing_data_policy(feature_name: str) -> dict[str, Any]:
    record = provenance_for_feature(feature_name)
    return {
        "feature_name": feature_name,
        "disabled": record.disabled_if_missing,
        "warning": f"{feature_name} disabled or downgraded: requires {record.coverage_required}.",
        "fallback_behavior": record.fallback_behavior,
        "confidence_label": record.confidence_label,
    }


def event_derived_position_policy() -> dict[str, Any]:
    return {
        "feature_group": "player_positions",
        "confidence_label": "low",
        "raw_data_type": "event_coordinates_proxy",
        "warning": "Event-derived average positions are lower confidence than tracking/360 data.",
    }


def write_feature_provenance_outputs(report_dir: str | Path = "reports") -> None:
    target = Path(report_dir)
    target.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame([record.to_dict() for record in base_feature_provenance_catalog()])
    frame.to_csv(target / "feature_provenance_catalog.csv", index=False)
    # Empty but schema-correct availability reports for dashboard placeholders.
    pd.DataFrame(columns=["match_id", "feature_group", "coverage_status", "confidence_label", "warning"]).to_csv(target / "feature_availability_by_match.csv", index=False)
    pd.DataFrame(columns=["team_id", "season", "feature_group", "coverage_status", "confidence_label", "warning"]).to_csv(target / "feature_availability_by_team_season.csv", index=False)


def save_feature_provenance(db_path: str | Path) -> int:
    create_schema(db_path)
    records = base_feature_provenance_catalog()
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO feature_provenance (
                feature_name, feature_group, raw_data_type, source_id, source_record_reference,
                is_raw, is_derived, derivation_description, as_of_date_rule,
                known_before_match_required, coverage_required, confidence_label,
                leakage_risk_level, fallback_behavior, disabled_if_missing
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r.feature_name, r.feature_group, r.raw_data_type, r.source_id, r.source_record_reference,
                    int(r.is_raw), int(r.is_derived), r.derivation_description, r.as_of_date_rule,
                    int(r.known_before_match_required), r.coverage_required, r.confidence_label,
                    r.leakage_risk_level, r.fallback_behavior, int(r.disabled_if_missing),
                )
                for r in records
            ],
        )
        conn.commit()
    return len(records)


def _dedupe(records: list[FeatureProvenanceRecord]) -> list[FeatureProvenanceRecord]:
    seen: dict[str, FeatureProvenanceRecord] = {}
    for record in records:
        seen[record.feature_name] = record
    return list(seen.values())
