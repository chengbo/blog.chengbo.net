from __future__ import annotations

import re


_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_JS_COMMENT_RE = re.compile(r"//.*?$|/\*.*?\*/", re.MULTILINE | re.DOTALL)
_HTML_GAP_RE = re.compile(r">\s+<")


def minify_css(content: str) -> str:
    content = _CSS_COMMENT_RE.sub("", content)
    content = re.sub(r"\s+", " ", content)
    content = re.sub(r"\s*([{}:;,])\s*", r"\1", content)
    return content.strip()


def minify_js(content: str) -> str:
    content = _JS_COMMENT_RE.sub("", content)
    content = re.sub(r"\s+", " ", content)
    content = re.sub(r"\s*([{}()=:;,\[\]])\s*", r"\1", content)
    return content.strip()


def minify_html(content: str) -> str:
    # Keep minification conservative to avoid changing rendered text semantics.
    content = _HTML_GAP_RE.sub("><", content)
    return content.strip()
