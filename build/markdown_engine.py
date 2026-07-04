from __future__ import annotations

from bs4 import BeautifulSoup
from markdown import markdown
from PIL import Image

from .models import Post


def render_markdown(source: str) -> str:
    return markdown(
        source,
        extensions=[
            "markdown.extensions.tables",
            "markdown.extensions.fenced_code",
        ],
    )


def excerpt_from_html(html: str, max_chars: int = 160) -> str:
    text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def render_post_fields(post: Post) -> None:
    html = render_markdown(post.body_markdown)
    post.body_html = html
    post.excerpt_text = excerpt_from_html(html)


def amplify_html(post_html: str) -> str:
    soup = BeautifulSoup(post_html, "html.parser")
    for img in soup.find_all("img"):
        img.name = "amp-img"
        img["layout"] = "responsive"

        src = img.get("src", "")
        if src.startswith("/static/images"):
            try:
                pil = Image.open("." + src)
                width, height = pil.size
                img["width"] = str(width)
                img["height"] = str(height)
            except OSError:
                img["width"] = "240"
                img["height"] = "180"
        else:
            img["width"] = "240"
            img["height"] = "180"

    return soup.prettify()
