from __future__ import annotations

from pathlib import Path

from .models import SiteConfig

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

try:
    import tomli
except ModuleNotFoundError:  # pragma: no cover
    tomli = None


class ConfigError(ValueError):
    pass


def _require_str(data: dict, key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"Missing or invalid config key: {key}")
    return value.strip()


def load_site_config(config_path: Path = Path("config.toml")) -> SiteConfig:
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    content = config_path.read_text(encoding="utf-8")

    if tomllib is not None:
        raw = tomllib.loads(content)
    elif tomli is not None:
        raw = tomli.loads(content)
    else:
        raise ConfigError("No TOML parser found. Install tomli or use Python 3.11+.")

    title = _require_str(raw, "title")
    baseurl = _require_str(raw, "baseurl").rstrip("/")

    paginate = raw.get("paginate", raw.get("Paginate", 10))
    if not isinstance(paginate, int) or paginate <= 0:
        raise ConfigError("paginate must be a positive integer")

    uglyurls = raw.get("uglyurls", True)
    if not isinstance(uglyurls, bool):
        raise ConfigError("uglyurls must be a boolean")

    content_dir = Path(raw.get("content_dir", "content"))
    template_dir = Path(raw.get("template_dir", "templates"))
    static_dir = Path(raw.get("static_dir", "static"))
    output_dir = Path(raw.get("output_dir", "output"))

    generate_amp = raw.get("generate_amp", True)
    if not isinstance(generate_amp, bool):
        raise ConfigError("generate_amp must be a boolean")

    hash_assets = raw.get("hash_assets", True)
    if not isinstance(hash_assets, bool):
        raise ConfigError("hash_assets must be a boolean")

    minify_html = raw.get("minify_html", True)
    if not isinstance(minify_html, bool):
        raise ConfigError("minify_html must be a boolean")

    minify_css = raw.get("minify_css", True)
    if not isinstance(minify_css, bool):
        raise ConfigError("minify_css must be a boolean")

    minify_js = raw.get("minify_js", True)
    if not isinstance(minify_js, bool):
        raise ConfigError("minify_js must be a boolean")

    optimize_images = raw.get("optimize_images", True)
    if not isinstance(optimize_images, bool):
        raise ConfigError("optimize_images must be a boolean")

    generate_webp = raw.get("generate_webp", True)
    if not isinstance(generate_webp, bool):
        raise ConfigError("generate_webp must be a boolean")

    precompress_gzip = raw.get("precompress_gzip", True)
    if not isinstance(precompress_gzip, bool):
        raise ConfigError("precompress_gzip must be a boolean")

    precompress_brotli = raw.get("precompress_brotli", True)
    if not isinstance(precompress_brotli, bool):
        raise ConfigError("precompress_brotli must be a boolean")

    return SiteConfig(
        title=title,
        baseurl=baseurl,
        paginate=paginate,
        uglyurls=uglyurls,
        content_dir=content_dir,
        template_dir=template_dir,
        static_dir=static_dir,
        output_dir=output_dir,
        generate_amp=generate_amp,
        hash_assets=hash_assets,
        minify_html=minify_html,
        minify_css=minify_css,
        minify_js=minify_js,
        optimize_images=optimize_images,
        generate_webp=generate_webp,
        precompress_gzip=precompress_gzip,
        precompress_brotli=precompress_brotli,
    )
