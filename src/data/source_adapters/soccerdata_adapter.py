from .base import make_adapter_class

SoccerDataAdapter = make_adapter_class("soccerdata", ["standings", "external_rankings", "aggregate_passing"], "Aggregator adapter; verify source terms.")

