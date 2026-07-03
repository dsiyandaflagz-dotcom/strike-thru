from .base import make_adapter_class

WikidataAdapter = make_adapter_class("wikidata_sparql", ["team_identity", "player_identity", "manager_context", "transfer_context"], "Structured public metadata; claims require confidence labels.")

