from src.dashboard.services import get_branding_config


def test_sidebar_uses_dark_strike_thru_logo_path() -> None:
    branding = get_branding_config({})

    assert branding["logo_dark_path"].endswith("assets/branding/strike-thru_logo_dark.png")
    assert branding["show_branding_logo"] is True

