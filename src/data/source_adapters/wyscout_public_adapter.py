from .base import make_adapter_class

WyscoutPublicAdapter = make_adapter_class("wyscout_public_event_dataset", ["events", "passes", "shots", "duels"], "Provider definitions are not always comparable.")

