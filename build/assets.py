from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from .minify import minify_css, minify_js


_HASHABLE_EXTENSIONS = {".css", ".js"}


def _file_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def _minify_asset(
    path: Path, minify_css_enabled: bool, minify_js_enabled: bool
) -> None:
    ext = path.suffix.lower()
    if ext == ".css" and minify_css_enabled:
        content = path.read_text(encoding="utf-8")
        path.write_text(minify_css(content), encoding="utf-8")
    elif ext == ".js" and minify_js_enabled:
        content = path.read_text(encoding="utf-8")
        path.write_text(minify_js(content), encoding="utf-8")


def _hash_assets(static_output_dir: Path) -> dict[str, str]:
    manifest: dict[str, str] = {}
    for path in static_output_dir.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in _HASHABLE_EXTENSIONS:
            continue

        rel = path.relative_to(static_output_dir).as_posix()
        data = path.read_bytes()
        digest = _file_hash(data)
        hashed_name = f"{path.stem}.{digest}{path.suffix}"
        hashed_path = path.with_name(hashed_name)
        path.rename(hashed_path)
        manifest[rel] = hashed_path.relative_to(static_output_dir).as_posix()
    return manifest


def process_static(
    static_dir: Path,
    output_dir: Path,
    hash_assets: bool,
    minify_css_enabled: bool,
    minify_js_enabled: bool,
) -> dict[str, str]:
    target = output_dir / "static"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(static_dir, target)

    for path in target.rglob("*"):
        if path.is_file():
            _minify_asset(
                path,
                minify_css_enabled=minify_css_enabled,
                minify_js_enabled=minify_js_enabled,
            )

    # Keep compatibility with root-level robots.txt while preserving /static/robots.txt.
    robots_src = target / "robots.txt"
    if robots_src.exists():
        shutil.copy2(robots_src, output_dir / "robots.txt")

    manifest = _hash_assets(target) if hash_assets else {}
    manifest_path = output_dir / "asset-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
    )
    return manifest
