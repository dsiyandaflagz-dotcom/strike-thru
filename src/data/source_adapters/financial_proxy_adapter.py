from .base import make_adapter_class

FinancialProxyAdapter = make_adapter_class("financial_proxy_adapter", ["financial_proxy_context"], "Budget/finance values are proxy unless official exact values exist.")

