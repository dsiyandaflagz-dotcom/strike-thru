from src.dashboard.services import get_branding_config


def test_strike_thru_branding_config_loads() -> None:
    config = get_branding_config({})

    assert config["app_name"] == "Strike-Thru"
    assert config["tagline"] == "The scores you need"
    assert config["logo_dark_path"] == "assets/branding/strike-thru_logo_dark.png"

