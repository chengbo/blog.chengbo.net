from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(slots=True)
class SiteConfig:
    title: str
    baseurl: str
    paginate: int = 10
    uglyurls: bool = True
    content_dir: Path = Path("content")
    template_dir: Path = Path("templates")
    static_dir: Path = Path("static")
    output_dir: Path = Path("output")
    generate_amp: bool = True
    hash_assets: bool = True
    minify_html: bool = True
    minify_css: bool = True
    minify_js: bool = True
    optimize_images: bool = True
    generate_webp: bool = True
    precompress_gzip: bool = True
    precompress_brotli: bool = True


@dataclass(slots=True)
class Post:
    source_path: Path
    title: str
    date: datetime
    slug: str
    body_markdown: str
    author: str | None = None
    tags: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    layout: str = "post"
    comments: bool = False
    draft: bool = False
    body_html: str = ""
    excerpt_text: str = ""

    @property
    def permalink(self) -> str:
        return f"/{self.date.strftime('%Y/%m/%d')}/{self.slug}.html"

    @property
    def amp_link(self) -> str:
        return f"/{self.date.strftime('%Y/%m/%d')}/{self.slug}.amp"


@dataclass(slots=True)
class RenderedPage:
    output_path: Path
    canonical_url: str
    lastmod: datetime | None = None


@dataclass
class SitemapEntry:
    loc: str
    lastmod: str | None = None
    changefreq: str = "monthly"
    priority: float = 0.5


@dataclass(slots=True)
class BuildResult:
    pages: list[RenderedPage] = field(default_factory=list)
    posts_count: int = 0
    tags_count: int = 0
