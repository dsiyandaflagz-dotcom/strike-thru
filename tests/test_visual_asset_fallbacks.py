from src.dashboard.assets import get_competition_logo, get_country_flag, visual_asset_status


def test_visual_asset_fallbacks_return_local_placeholders(tmp_path) -> None:
    placeholders = tmp_path / "placeholders"
    placeholders.mkdir(parents=True)
    (placeholders / "default_competition_logo.png").write_bytes(b"placeholder")
    (placeholders / "default_country_flag.png").write_bytes(b"placeholder")

    assert get_competition_logo("missing", assets_dir=tmp_path).path.name == "default_competition_logo.png"
    assert get_country_flag("missing", assets_dir=tmp_path).path.name == "default_country_flag.png"


def test_visual_asset_status_marks_assets_ui_only() -> None:
    rows = visual_asset_status({"branding": {}})
    assert rows
    assert all(row["ui_only"] is True for row in rows)

