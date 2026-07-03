from __future__ import annotations


def transfer_event_confidence(confirmation_status: str) -> dict[str, object]:
    normalized = str(confirmation_status).lower()
    if normalized in {"confirmed", "official"}:
        return {"confidence_label": "high", "model_effect": "eligible_context_signal", "is_rumour": False}
    if normalized in {"rumour", "linked", "unconfirmed"}:
        return {"confidence_label": "weak", "model_effect": "weak_or_no_direct_effect", "is_rumour": True}
    return {"confidence_label": "unverified", "model_effect": "disabled_until_verified", "is_rumour": False}

