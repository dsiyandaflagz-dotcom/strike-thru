from .base import make_adapter_class

ManualCsvAdapter = make_adapter_class("manual_csv", ["match_results", "news_context", "manager_context", "transfer_context"], "Manual verified data only.", is_manual=True)

