from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .minify import minify_html as minify_html_text
from .models import Post, RenderedPage, SiteConfig
from .paginator import Pagination, paginate_items


@dataclass(slots=True)
class TemplatePostView:
    post: Post
    markdown_renderer: Callable[[str], str]
    amp_renderer: Callable[[str], str]

    @property
    def meta(self) -> dict:
        return {
            "title": self.post.title,
            "date": self.post.date,
            "tags": self.post.tags,
            "categories": self.post.categories,
            "author": self.post.author,
            "layout": self.post.layout,
            "comments": self.post.comments,
            "file_name": self.post.slug,
        }

    def to_markdown(self) -> str:
        return self.post.body_html or self.markdown_renderer(self.post.body_markdown)

    def amplify(self) -> str:
        return self.amp_renderer(self.to_markdown())

    def permanent_link(self) -> str:
        return self.post.permalink

    def amp_link(self) -> str:
        return self.post.amp_link


def _write_file(
    output_dir: Path, rel_path: str, content: str, minify_html: bool
) -> Path:
    target = output_dir / rel_path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    if minify_html and target.suffix == ".html":
        content = minify_html_text(content)
    target.write_text(content, encoding="utf-8")
    return target


def _output_for_route(route: str) -> str:
    if route == "/":
        return "index.html"
    clean = route.strip("/")
    if clean.endswith(".html") or clean.endswith(".amp") or clean.endswith(".xml"):
        return clean
    return f"{clean}/index.html"


def _build_env(config: SiteConfig, asset_manifest: dict[str, str]) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(config.template_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    def _url_for(endpoint: str, **kwargs: str) -> str:
        if endpoint == "static":
            filename = kwargs.get("filename", "")
            rel = filename.lstrip("/")
            mapped = asset_manifest.get(rel, rel)
            return "/static/" + mapped
        raise ValueError(f"Unsupported endpoint in static build: {endpoint}")

    env.globals["url_for"] = _url_for
    env.globals["config"] = {
        "SITE_TITLE": config.title,
        "BASE_URL": config.baseurl,
    }
    return env


def _make_page_url_fn(base_route: str) -> Callable[[int], str]:
    """Return a url_for_other_page function bound to a specific base route."""

    def _fn(p: int) -> str:
        return base_route if p <= 1 else f"{base_route}/page/{p}"

    return _fn


def _render_taxonomy_pages(
    env: Environment,
    config: SiteConfig,
    views: list[TemplatePostView],
    base_route: str,
    page_title: str,
    output_dir: Path,
) -> list[RenderedPage]:
    """Render one or more paginated listing pages for a taxonomy term."""
    results: list[RenderedPage] = []
    total = len(views)
    total_pages = max(1, (total + config.paginate - 1) // config.paginate)
    env.globals["url_for_other_page"] = _make_page_url_fn(base_route)

    for page_num in range(1, total_pages + 1):
        chunk = paginate_items(views, page_num, config.paginate)
        pagination = Pagination(
            page=page_num, per_page=config.paginate, total_count=total
        )
        route = base_route if page_num == 1 else f"{base_route}/page/{page_num}"

        html = env.get_template("index.html").render(
            posts=chunk,
            pagination=pagination,
            page_title=page_title,
            canonical_url=f"{config.baseurl}{route}",
            noindex=page_num > 1,
        )
        output_path = _write_file(
            output_dir, _output_for_route(route), html, config.minify_html
        )
        results.append(
            RenderedPage(
                output_path=output_path,
                canonical_url=f"{config.baseurl}{route}",
                lastmod=views[0].post.date,
            )
        )
    return results


def render_site(
    config: SiteConfig,
    posts: list[Post],
    about_page: Post,
    markdown_renderer: Callable[[str], str],
    amp_renderer: Callable[[str], str],
    asset_manifest: dict[str, str],
) -> list[RenderedPage]:
    env = _build_env(config, asset_manifest)
    rendered_pages: list[RenderedPage] = []

    views = [TemplatePostView(p, markdown_renderer, amp_renderer) for p in posts]
    about_view = TemplatePostView(about_page, markdown_renderer, amp_renderer)

    # ── Home pagination ──────────────────────────────────────────────────────
    total = len(views)
    total_pages = max(1, (total + config.paginate - 1) // config.paginate)

    def _home_page_url(p: int) -> str:
        return "/" if p <= 1 else f"/page/{p}"

    env.globals["url_for_other_page"] = _home_page_url

    for page_num in range(1, total_pages + 1):
        chunk = paginate_items(views, page_num, config.paginate)
        pagination = Pagination(
            page=page_num, per_page=config.paginate, total_count=total
        )
        route = "/" if page_num == 1 else f"/page/{page_num}"
        html = env.get_template("index.html").render(
            posts=chunk,
            pagination=pagination,
            canonical_url=f"{config.baseurl}{route}",
            noindex=page_num > 1,
        )
        output_path = _write_file(
            config.output_dir, _output_for_route(route), html, config.minify_html
        )
        rendered_pages.append(
            RenderedPage(
                output_path=output_path,
                canonical_url=f"{config.baseurl}{route}",
                lastmod=views[0].post.date if views else datetime.utcnow(),
            )
        )

    # ── Individual posts + optional AMP ─────────────────────────────────────
    for view in views:
        html = env.get_template("post.html").render(post=view)
        output_path = _write_file(
            config.output_dir,
            _output_for_route(view.permanent_link()),
            html,
            config.minify_html,
        )
        rendered_pages.append(
            RenderedPage(
                output_path=output_path,
                canonical_url=f"{config.baseurl}{view.permanent_link()}",
                lastmod=view.post.date,
            )
        )

        if config.generate_amp:
            amp_html = env.get_template("amp/post.html").render(post=view)
            amp_path = _write_file(
                config.output_dir,
                _output_for_route(view.amp_link()),
                amp_html,
                config.minify_html,
            )
            rendered_pages.append(
                RenderedPage(
                    output_path=amp_path,
                    canonical_url=f"{config.baseurl}{view.amp_link()}",
                    lastmod=view.post.date,
                )
            )

    # ── About page ───────────────────────────────────────────────────────────
    about_html = env.get_template("post.html").render(post=about_view)
    about_path = _write_file(
        config.output_dir, _output_for_route("/about"), about_html, config.minify_html
    )
    rendered_pages.append(
        RenderedPage(
            output_path=about_path,
            canonical_url=f"{config.baseurl}/about",
            lastmod=about_page.date,
        )
    )

    # ── Paginated tag pages ──────────────────────────────────────────────────
    tags: dict[str, list[TemplatePostView]] = defaultdict(list)
    for view in views:
        for tag in view.post.tags:
            tags[tag].append(view)

    for tag, tag_views in sorted(tags.items()):
        rendered_pages.extend(
            _render_taxonomy_pages(
                env,
                config,
                tag_views,
                base_route=f"/tag/{tag}",
                page_title=f"{tag.title()} - {config.title}",
                output_dir=config.output_dir,
            )
        )

    # ── Paginated category pages ─────────────────────────────────────────────
    categories: dict[str, list[TemplatePostView]] = defaultdict(list)
    for view in views:
        for cat in view.post.categories:
            categories[cat].append(view)

    for cat, cat_views in sorted(categories.items()):
        rendered_pages.extend(
            _render_taxonomy_pages(
                env,
                config,
                cat_views,
                base_route=f"/category/{cat}",
                page_title=f"{cat.title()} - {config.title}",
                output_dir=config.output_dir,
            )
        )

    # ── Archive pages ────────────────────────────────────────────────────────
    year_map: dict[int, list[TemplatePostView]] = defaultdict(list)
    month_map: dict[tuple, list[TemplatePostView]] = defaultdict(list)
    for view in views:
        year_map[view.post.date.year].append(view)
        month_map[(view.post.date.year, view.post.date.month)].append(view)

    for year, year_views in sorted(year_map.items()):
        route = f"/archive/{year}/"
        html = env.get_template("archive.html").render(
            posts=year_views,
            archive_label=str(year),
            canonical_url=f"{config.baseurl}{route}",
        )
        output_path = _write_file(
            config.output_dir, _output_for_route(route), html, config.minify_html
        )
        rendered_pages.append(
            RenderedPage(
                output_path=output_path,
                canonical_url=f"{config.baseurl}{route}",
                lastmod=year_views[0].post.date,
            )
        )

    for (year, month), month_views in sorted(month_map.items()):
        route = f"/archive/{year}/{month:02d}/"
        html = env.get_template("archive.html").render(
            posts=month_views,
            archive_label=f"{year}/{month:02d}",
            canonical_url=f"{config.baseurl}{route}",
        )
        output_path = _write_file(
            config.output_dir, _output_for_route(route), html, config.minify_html
        )
        rendered_pages.append(
            RenderedPage(
                output_path=output_path,
                canonical_url=f"{config.baseurl}{route}",
                lastmod=month_views[0].post.date,
            )
        )

    # ── 404 ──────────────────────────────────────────────────────────────────
    not_found_html = env.get_template("404.html").render()
    _write_file(config.output_dir, "404.html", not_found_html, config.minify_html)

    # Sitemap and feeds are generated separately by build/sitemap.py and build/feeds.py
    return rendered_pages
