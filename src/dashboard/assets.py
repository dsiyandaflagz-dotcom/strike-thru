from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AssetResolution:
    path: Path
    exists: bool
    fallback_text: str
    warning: str


def resolve_brand_asset(path: str | Path | None, fallback_text: str | None = None) -> AssetResolution:
    target = Path(path or "")
    exists = bool(path) and target.exists()
    text = fallback_text or ""
    warning = "" if exists else "Brand asset missing; using text fallback."
    return AssetResolution(target, exists, text, warning)


def resolve_local_asset(path: str | Path | None, placeholder_path: str | Path, label: str = "asset") -> AssetResolution:
    target = Path(path or "")
    if path and target.exists():
        return AssetResolution(target, True, "", "")
    placeholder = Path(placeholder_path)
    warning = f"{label} missing; local placeholder used."
    return AssetResolution(placeholder, placeholder.exists(), "", warning)


def get_team_crest(team_id: Any, assets_dir: str | Path = "assets") -> AssetResolution:
    target = Path(assets_dir) / "crests" / "teams" / f"{team_id}.png"
    return resolve_local_asset(target, Path(assets_dir) / "placeholders" / "default_team_crest.png", "team crest")


def get_competition_logo(competition_id: Any, assets_dir: str | Path = "assets") -> AssetResolution:
    target = Path(assets_dir) / "crests" / "competitions" / f"{competition_id}.png"
    return resolve_local_asset(target, Path(assets_dir) / "placeholders" / "default_competition_logo.png", "competition logo")


def get_country_flag(country_id: Any, assets_dir: str | Path = "assets") -> AssetResolution:
    target = Path(assets_dir) / "crests" / "countries" / f"{country_id}.png"
    return resolve_local_asset(target, Path(assets_dir) / "placeholders" / "default_country_flag.png", "country flag")


def visual_asset_status(config: dict[str, Any], assets_dir: str | Path = "assets") -> list[dict[str, Any]]:
    branding = config.get("branding", {})
    rows = []
    for key in [
        "logo_dark_path",
        "logo_light_path",
        "icon_path",
        "mark_path",
        "wordmark_path",
        "monochrome_path",
        "favicon_path",
    ]:
        path = Path(branding.get(key, ""))
        rows.append({
            "asset_type": key,
            "path": str(path),
            "status": "available" if path.exists() else "missing",
            "ui_only": True,
        })
    for path in [
        Path(assets_dir) / "placeholders" / "default_team_crest.png",
        Path(assets_dir) / "placeholders" / "default_competition_logo.png",
        Path(assets_dir) / "placeholders" / "default_country_flag.png",
    ]:
        rows.append({
            "asset_type": path.stem,
            "path": str(path),
            "status": "available" if path.exists() else "missing",
            "ui_only": True,
        })
    return rows

