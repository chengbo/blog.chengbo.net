from __future__ import annotations

import json
from pathlib import Path


REQUIRED_PATHS = [
    "index.html",
    "sitemap.xml",
    "feed.xml",
    "atom.xml",
    "asset-manifest.json",
    "robots.txt",
]


def main() -> int:
    out = Path("output")
    failures: list[str] = []

    for rel in REQUIRED_PATHS:
        if not (out / rel).exists():
            failures.append(f"missing required file: {rel}")

    manifest_path = out / "asset-manifest.json"
    if manifest_path.exists():
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        for source, hashed in data.items():
            if not (out / "static" / hashed).exists():
                failures.append(f"manifest target missing: {hashed} (from {source})")

    gz_files = list(out.rglob("*.gz"))
    br_files = list(out.rglob("*.br"))
    if not gz_files:
        failures.append("no .gz precompressed files found")
    if not br_files:
        failures.append("no .br precompressed files found")

    webp_files = (
        list((out / "static" / "images").rglob("*.webp"))
        if (out / "static" / "images").exists()
        else []
    )
    if not webp_files:
        failures.append("no .webp images found under output/static/images")

    if failures:
        for msg in failures:
            print(f"FAIL: {msg}")
        return 1

    print("Smoke test passed.")
    print(f"gz files: {len(gz_files)}")
    print(f"br files: {len(br_files)}")
    print(f"webp files: {len(webp_files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
