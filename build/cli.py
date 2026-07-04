from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from .assets import process_static
from .compress import precompress_output
from .config import load_site_config
from .feeds import build_feeds
from .images import optimize_images
from .loader import discover_posts, read_about_page
from .markdown_engine import amplify_html, render_post_fields, render_markdown
from .render import render_site
from .sitemap import build_sitemap


def build(config_path: Path, clean: bool) -> int:
    config = load_site_config(config_path)

    if clean and config.output_dir.exists():
        shutil.rmtree(config.output_dir)

    config.output_dir.mkdir(parents=True, exist_ok=True)

    posts = discover_posts(config.content_dir)
    about = read_about_page(config.content_dir)

    for post in posts:
        render_post_fields(post)
    render_post_fields(about)

    asset_manifest = process_static(
        config.static_dir,
        config.output_dir,
        hash_assets=config.hash_assets,
        minify_css_enabled=config.minify_css,
        minify_js_enabled=config.minify_js,
    )

    pages = render_site(
        config=config,
        posts=posts,
        about_page=about,
        markdown_renderer=render_markdown,
        amp_renderer=amplify_html,
        asset_manifest=asset_manifest,
    )
    feed_pages = build_feeds(posts, config, config.template_dir, config.output_dir)
    build_sitemap(pages + feed_pages, config, config.template_dir, config.output_dir)

    optimized_images = 0
    generated_webp = 0
    if config.optimize_images:
        optimized_images, generated_webp = optimize_images(
            config.output_dir,
            generate_webp=config.generate_webp,
        )

    gz_count, br_count = precompress_output(
        config.output_dir,
        gzip_enabled=config.precompress_gzip,
        brotli_enabled=config.precompress_brotli,
    )

    unique_tags = {tag for post in posts for tag in post.tags}
    unique_cats = {cat for post in posts for cat in post.categories}
    years = {post.date.year for post in posts}
    print(
        f"Build complete: {len(posts)} posts, {len(pages)} pages, "
        f"{len(unique_tags)} tags, {len(unique_cats)} categories, "
        f"{len(years)} archive years, {len(asset_manifest)} hashed assets, "
        f"{optimized_images} optimized images, {generated_webp} webp files, "
        f"{gz_count} .gz and {br_count} .br precompressed files → {config.output_dir}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Static site builder")
    parser.add_argument("--config", default="config.toml", help="Path to config.toml")
    parser.add_argument(
        "--clean",
        action="store_true",
        default=True,
        help="Clean output directory before build (default: true)",
    )
    parser.add_argument(
        "--no-clean",
        dest="clean",
        action="store_false",
        help="Do not clean output directory before build",
    )

    args = parser.parse_args()
    return build(Path(args.config), clean=args.clean)
