from src.dashboard.assets import resolve_brand_asset


def test_missing_brand_logo_falls_back_to_text(tmp_path) -> None:
    result = resolve_brand_asset(tmp_path / "missing.png", fallback_text="Strike-Thru\nThe scores you need")

    assert result.exists is False
    assert "Strike-Thru" in result.fallback_text
    assert result.warning

