from __future__ import annotations

from datetime import datetime
from pathlib import Path

import yaml

from .models import Post


class ContentError(ValueError):
    pass


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ContentError("File does not start with front matter")

    try:
        _, rest = text.split("---\n", 1)
        meta_raw, body = rest.split("\n---\n", 1)
    except ValueError as exc:
        raise ContentError("Invalid front matter format") from exc

    meta = yaml.safe_load(meta_raw) or {}
    if not isinstance(meta, dict):
        raise ContentError("Front matter must be a mapping")

    return meta, body


def _to_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError as exc:
            raise ContentError(f"Invalid date value: {value}") from exc
    raise ContentError("date must be an ISO string or datetime")


def _normalize_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    raise ContentError("Expected list value in front matter")


def read_post(file_path: Path) -> Post:
    meta, body = split_front_matter(file_path.read_text(encoding="utf-8"))

    title = meta.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ContentError(f"Missing title in {file_path}")

    date = _to_datetime(meta.get("date"))

    slug = file_path.stem

    return Post(
        source_path=file_path,
        title=title.strip(),
        date=date,
        slug=slug,
        body_markdown=body,
        author=str(meta.get("author", "")).strip() or None,
        tags=[t.lower() for t in _normalize_list(meta.get("tags"))],
        categories=[c.lower() for c in _normalize_list(meta.get("categories"))],
        layout=str(meta.get("layout", "post")).strip() or "post",
        comments=bool(meta.get("comments", False)),
        draft=bool(meta.get("draft", False)),
    )


def discover_posts(content_dir: Path) -> list[Post]:
    posts: list[Post] = []

    for file_path in sorted(content_dir.rglob("*.md")):
        # Keep about page as a page, not a dated post.
        if file_path.as_posix() == "content/about/index.md":
            continue
        post = read_post(file_path)
        if post.draft:
            continue
        posts.append(post)

    posts.sort(key=lambda p: p.date, reverse=True)

    seen: set[str] = set()
    for post in posts:
        if post.permalink in seen:
            raise ContentError(f"Duplicate permalink: {post.permalink}")
        seen.add(post.permalink)

    return posts


def read_about_page(content_dir: Path) -> Post:
    about_path = content_dir / "about" / "index.md"
    if not about_path.exists():
        raise ContentError(f"Missing about page: {about_path}")
    return read_post(about_path)
