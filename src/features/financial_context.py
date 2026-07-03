from __future__ import annotations


def financial_proxy_snapshot(team: str, budget_score: float | None, *, source: str, official_exact_value: bool = False) -> dict[str, object]:
    if budget_score is None:
        return {"team": team, "enabled": False, "coverage_status": "missing", "warning": "Financial context missing; no value invented."}
    return {
        "team": team,
        "budget_score": float(budget_score),
        "source": source,
        "is_proxy": not official_exact_value,
        "confidence_label": "high" if official_exact_value else "proxy",
    }

