from src.features.financial_context import financial_proxy_snapshot


def test_financial_context_proxy_labels() -> None:
    proxy = financial_proxy_snapshot("A", 0.7, source="deloitte_money_league")
    assert proxy["is_proxy"] is True
    assert proxy["confidence_label"] == "proxy"
    missing = financial_proxy_snapshot("A", None, source="none")
    assert missing["enabled"] is False

