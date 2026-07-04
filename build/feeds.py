from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .models import Post, RenderedPage, SiteConfig


FEED_SIZE = 20


def build_feeds(
    posts: list[Post],
    config: SiteConfig,
    template_dir: Path,
    output_dir: Path,
) -> list[RenderedPage]:
    """Render RSS and Atom feeds from the most recent posts."""
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["xml"]),
    )
    ctx = {"config": {"SITE_TITLE": config.title, "BASE_URL": config.baseurl}}
    recent = posts[:FEED_SIZE]
    result: list[RenderedPage] = []

    rss_path = output_dir / "feed.xml"
    rss_path.write_text(
        env.get_template("rss.xml").render(posts=recent, **ctx), encoding="utf-8"
    )
    result.append(
        RenderedPage(output_path=rss_path, canonical_url=f"{config.baseurl}/feed.xml")
    )

    atom_path = output_dir / "atom.xml"
    atom_path.write_text(
        env.get_template("atom.xml").render(posts=recent, **ctx), encoding="utf-8"
    )
    result.append(
        RenderedPage(output_path=atom_path, canonical_url=f"{config.baseurl}/atom.xml")
    )

    return result
