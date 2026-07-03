from .base import make_adapter_class

FootballDataOrgAdapter = make_adapter_class("football_data_org", ["fixtures", "standings", "match_results"], "Requires legal API key and rate limits.", requires_api_key=True)

