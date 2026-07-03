from .base import make_adapter_class

StatsBombOpenAdapter = make_adapter_class("statsbomb_open_data", ["events", "passes", "shots", "lineups", "positional_freeze_frame"], "Open-data competition coverage only.")

