from __future__ import annotations

from pathlib import Path

from PIL import Image


_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def optimize_images(
    output_dir: Path,
    generate_webp: bool,
    quality: int = 82,
) -> tuple[int, int]:
    """Optimize raster images in output/static/images and optionally write webp variants.

    Returns (optimized_count, webp_generated_count).
    """
    images_root = output_dir / "static" / "images"
    if not images_root.exists():
        return 0, 0

    optimized = 0
    webp_created = 0

    for path in images_root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in _IMAGE_EXTENSIONS:
            continue

        try:
            with Image.open(path) as img:
                save_kwargs: dict[str, object] = {"optimize": True}
                if path.suffix.lower() in {".jpg", ".jpeg"}:
                    save_kwargs["quality"] = quality
                    save_kwargs["progressive"] = True
                img.save(path, **save_kwargs)
            optimized += 1
        except OSError:
            continue

        if not generate_webp:
            continue

        webp_path = path.with_suffix(".webp")
        try:
            with Image.open(path) as img:
                if img.mode not in {"RGB", "RGBA"}:
                    img = img.convert("RGB")
                img.save(webp_path, format="WEBP", quality=quality, method=6)
            webp_created += 1
        except OSError:
            continue

    return optimized, webp_created
