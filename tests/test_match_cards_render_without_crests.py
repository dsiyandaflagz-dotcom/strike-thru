from src.dashboard.assets import get_team_crest


def test_match_cards_can_use_placeholder_when_crest_missing(tmp_path) -> None:
    placeholder_dir = tmp_path / "placeholders"
    placeholder_dir.mkdir(parents=True)
    (placeholder_dir / "default_team_crest.png").write_bytes(b"placeholder")

    result = get_team_crest("missing-team", assets_dir=tmp_path)

    assert result.path.name == "default_team_crest.png"
    assert "placeholder" in result.warning

