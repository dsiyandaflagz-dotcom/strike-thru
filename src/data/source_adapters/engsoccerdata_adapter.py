from .base import make_adapter_class

EngSoccerDataAdapter = make_adapter_class("engsoccerdata", ["match_results", "fixtures"], "Historical English football coverage.")

