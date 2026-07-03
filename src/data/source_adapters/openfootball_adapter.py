from .base import make_adapter_class

OpenFootballAdapter = make_adapter_class("openfootball_football_json", ["match_results", "fixtures"], "Public results coverage varies by competition.")

