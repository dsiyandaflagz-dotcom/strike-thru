import pytest

from src.data_ingestion.api_clients.api_football import APIFootballClient
from src.data_ingestion.api_clients.football_data_org import FootballDataOrgClient


def test_football_data_org_client_requires_env_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FOOTBALL_DATA_ORG_API_KEY", raising=False)
    client = FootballDataOrgClient(rate_limit_seconds=0)

    with pytest.raises(RuntimeError, match="FOOTBALL_DATA_ORG_API_KEY"):
        client.get_api_key()


def test_api_football_client_requires_env_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_FOOTBALL_API_KEY", raising=False)
    client = APIFootballClient(rate_limit_seconds=0)

    with pytest.raises(RuntimeError, match="API_FOOTBALL_API_KEY"):
        client.get_api_key()


def test_api_football_forbidden_endpoints_are_blocked_before_keys() -> None:
    client = APIFootballClient(rate_limit_seconds=0)

    for endpoint in ["odds", "bookmakers", "predictions", "fixtures/betting"]:
        with pytest.raises(ValueError, match="forbidden"):
            client.validate_endpoint_allowed(endpoint)

    client.validate_endpoint_allowed("fixtures")
    client.validate_endpoint_allowed("players/squads")

