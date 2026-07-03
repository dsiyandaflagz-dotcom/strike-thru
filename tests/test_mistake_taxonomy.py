from pathlib import Path

from src.evo_dev.mistake_taxonomy import (
    MistakeCode,
    classify_error_analysis,
    get_mistake_definition,
    list_mistake_definitions,
)
from src.evo_dev.operator_history import OperatorEvent, record_operator_event, summarize_operator_history


def test_all_required_mistake_codes_exist() -> None:
    codes = {definition["code"] for definition in list_mistake_definitions()}

    assert {code.value for code in MistakeCode}.issubset(codes)


def test_mistake_code_maps_to_allowed_actions() -> None:
    draw = get_mistake_definition(MistakeCode.UNDERPREDICTED_DRAW)
    favourite = get_mistake_definition("OVERCONFIDENT_FAVOURITE")
    manager = get_mistake_definition("NEW_MANAGER_FAILURE")
    leakage = get_mistake_definition("LEAKAGE_SUSPECTED")

    assert "increase draw prior" in draw.allowed_actions
    assert "increase upset-risk penalty" in favourite.allowed_actions
    assert "mutate manager-change windows" in manager.allowed_actions
    assert "kill candidate" in leakage.allowed_actions
    assert leakage.kill_candidate is True


def test_error_analysis_produces_mistake_codes() -> None:
    report = {
        "draw_quality": {"underpredicted_draws": 2},
        "overconfident_favourites": [{"match_id": 1}],
        "low_data_international_failures": {"rows": 1},
        "manager_change_failures": {"rows": 1},
        "failures_by_home_away_neutral": {"neutral": {"rows": 1}},
        "overall": {"log_loss": 3.0},
        "warnings": ["leakage suspected in feature group"],
    }

    codes = classify_error_analysis(report)

    assert MistakeCode.UNDERPREDICTED_DRAW in codes
    assert MistakeCode.OVERCONFIDENT_FAVOURITE in codes
    assert MistakeCode.LOW_DATA_TEAM_FAILURE in codes
    assert MistakeCode.NEW_MANAGER_FAILURE in codes
    assert MistakeCode.NEUTRAL_VENUE_FAILURE in codes
    assert MistakeCode.CALIBRATION_COLLAPSE in codes
    assert MistakeCode.LEAKAGE_SUSPECTED in codes


def test_operator_history_tracks_success_failure(tmp_path: Path) -> None:
    db_path = tmp_path / "football.sqlite3"
    record_operator_event(db_path, OperatorEvent("run_1", "draw_correction", True))
    record_operator_event(db_path, OperatorEvent("run_1", "draw_correction", False, notes="no improvement"))
    record_operator_event(db_path, OperatorEvent("run_1", "protected_probe", False, True, "blocked"))

    summary = summarize_operator_history(db_path)
    draw = summary[summary["operator_name"] == "draw_correction"].iloc[0]
    protected = summary[summary["operator_name"] == "protected_probe"].iloc[0]

    assert draw["attempts"] == 2
    assert draw["successes"] == 1
    assert draw["success_rate"] == 0.5
    assert protected["protected_hub_attempts"] == 1

