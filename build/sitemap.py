from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .models import RenderedPage, SiteConfig, SitemapEntry


_SKIP_SUFFIXES = (".amp", "feed.xml", "atom.xml", "sitemap.xml")


def _classify(path: str) -> tuple[str, float] | None:
    """Return (changefreq, priority) for a URL path, or None to exclude it."""
    if "/page/" in path:
        return None  # paginated pages excluded from sitemap
    if path in ("", "/"):
        return "daily", 0.8
    if path in ("/about", "/about/"):
        return "yearly", 0.3
    if "/tag/" in path or "/category/" in path:
        return "weekly", 0.4
    if "/archive/" in path:
        return "monthly", 0.3
    return "yearly", 0.5


def _build_entries(pages: list[RenderedPage], baseurl: str) -> list[SitemapEntry]:
    entries: list[SitemapEntry] = []
    for page in pages:
        url = page.canonical_url
        if any(url.endswith(s) for s in _SKIP_SUFFIXES):
            continue
        path = url[len(baseurl) :] or "/"
        result = _classify(path)
        if result is None:
            continue
        changefreq, priority = result
        lastmod = page.lastmod.strftime("%Y-%m-%d") if page.lastmod else None
        entries.append(
            SitemapEntry(
                loc=url, lastmod=lastmod, changefreq=changefreq, priority=priority
            )
        )
    return entries


def build_sitemap(
    pages: list[RenderedPage],
    config: SiteConfig,
    template_dir: Path,
    output_dir: Path,
) -> None:
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["xml"]),
    )
    entries = _build_entries(pages, config.baseurl)
    xml = env.get_template("sitemap.xml").render(
        urls=entries,
        config={"SITE_TITLE": config.title, "BASE_URL": config.baseurl},
    )
    (output_dir / "sitemap.xml").write_text(xml, encoding="utf-8")
