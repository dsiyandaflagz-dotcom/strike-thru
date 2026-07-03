from .base import make_adapter_class

ClubEloAdapter = make_adapter_class("clubelo", ["external_rankings", "elo_strength"], "Use only ranking snapshots known by as_of_date.")

