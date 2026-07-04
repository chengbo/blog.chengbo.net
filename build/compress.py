from __future__ import annotations

import gzip
from pathlib import Path

import brotli


_COMPRESSIBLE_EXTENSIONS = {
    ".html",
    ".xml",
    ".css",
    ".js",
    ".json",
    ".txt",
    ".svg",
}


def _gzip_bytes(data: bytes) -> bytes:
    return gzip.compress(data, compresslevel=9)


def _brotli_bytes(data: bytes) -> bytes:
    return brotli.compress(data, quality=11)


def precompress_output(
    output_dir: Path,
    gzip_enabled: bool,
    brotli_enabled: bool,
) -> tuple[int, int]:
    """Generate .gz and .br sidecar files for compressible output assets.

    Returns (gzip_count, brotli_count).
    """
    gzip_count = 0
    brotli_count = 0

    for path in output_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in _COMPRESSIBLE_EXTENSIONS:
            continue
        if path.name.endswith(".gz") or path.name.endswith(".br"):
            continue

        data = path.read_bytes()
        if not data:
            continue

        if gzip_enabled:
            gz_path = Path(str(path) + ".gz")
            gz_path.write_bytes(_gzip_bytes(data))
            gzip_count += 1

        if brotli_enabled:
            br_path = Path(str(path) + ".br")
            br_path.write_bytes(_brotli_bytes(data))
            brotli_count += 1

    return gzip_count, brotli_count
