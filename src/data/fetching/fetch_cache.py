from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
from typing import Any


@dataclass(frozen=True)
class CachedRawFile:
    source_name: str
    path: str
    checksum: str
    fetched_at: str
    metadata_path: str


def cache_raw_response(
    source_name: str,
    response_or_file: str | bytes | Path | dict[str, Any] | list[Any],
    metadata: dict[str, Any] | None = None,
    *,
    root_dir: str | Path = "data/raw",
    filename: str | None = None,
) -> CachedRawFile:
    metadata = metadata or {}
    source_dir = Path(root_dir) / source_name
    source_dir.mkdir(parents=True, exist_ok=True)
    fetched_at = datetime.now(timezone.utc).isoformat()
    suffix = _suffix(response_or_file)
    filename = filename or f"raw_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}{suffix}"
    path = source_dir / filename

    payload = _to_bytes(response_or_file)
    checksum = sha256(payload).hexdigest()
    existing = next(source_dir.glob(f"*.{checksum}.raw"), None)
    if existing:
        path = existing
    else:
        path.write_bytes(payload)
        marker = source_dir / f"{path.stem}.{checksum}.raw"
        if marker != path:
            marker.write_bytes(payload)
            path = marker

    metadata_path = path.with_suffix(path.suffix + ".metadata.json")
    metadata_payload = {
        "source_name": source_name,
        "raw_path": str(path),
        "checksum": checksum,
        "fetched_at": fetched_at,
        **metadata,
    }
    metadata_path.write_text(json.dumps(metadata_payload, indent=2, sort_keys=True), encoding="utf-8")
    return CachedRawFile(source_name, str(path), checksum, fetched_at, str(metadata_path))


def list_cached_files(source_name: str, *, root_dir: str | Path = "data/raw") -> list[CachedRawFile]:
    source_dir = Path(root_dir) / source_name
    if not source_dir.exists():
        return []
    rows: list[CachedRawFile] = []
    for metadata_path in sorted(source_dir.glob("*.metadata.json")):
        try:
            payload = json.loads(metadata_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        rows.append(CachedRawFile(
            source_name=str(payload.get("source_name", source_name)),
            path=str(payload.get("raw_path", "")),
            checksum=str(payload.get("checksum", "")),
            fetched_at=str(payload.get("fetched_at", "")),
            metadata_path=str(metadata_path),
        ))
    return rows


def latest_cached_file(source_name: str, *, root_dir: str | Path = "data/raw") -> CachedRawFile | None:
    cached = list_cached_files(source_name, root_dir=root_dir)
    if not cached:
        return None
    return sorted(cached, key=lambda item: item.fetched_at)[-1]


def _to_bytes(response_or_file: str | bytes | Path | dict[str, Any] | list[Any]) -> bytes:
    if isinstance(response_or_file, bytes):
        return response_or_file
    if isinstance(response_or_file, Path):
        return response_or_file.read_bytes()
    if isinstance(response_or_file, (dict, list)):
        return json.dumps(response_or_file, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return str(response_or_file).encode("utf-8")


def _suffix(response_or_file: Any) -> str:
    if isinstance(response_or_file, (dict, list)):
        return ".json"
    if isinstance(response_or_file, Path) and response_or_file.suffix:
        return response_or_file.suffix
    return ".txt"

