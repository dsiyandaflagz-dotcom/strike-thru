from .base import make_adapter_class

InternationalResultsAdapter = make_adapter_class("martj_international_results", ["match_results", "international_context"], "International results only; no player/event context.")

