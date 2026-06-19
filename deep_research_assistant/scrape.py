from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib import request


class _ReadableTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._title_parts: list[str] = []
        self._text_parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "svg", "nav", "footer", "form"}:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg", "nav", "footer", "form"}:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag == "title":
            self._in_title = False
            self.title = _clean(" ".join(self._title_parts))

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        elif self._skip_depth == 0:
            cleaned = _clean(data)
            if len(cleaned) >= 30:
                self._text_parts.append(cleaned)

    @property
    def text(self) -> str:
        return _clean("\n".join(self._text_parts))


def scrape_url(url: str, *, max_chars: int = 12000) -> tuple[str, str]:
    req = request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
            )
        },
    )
    with request.urlopen(req, timeout=30) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            raise ValueError(f"Unsupported content type: {content_type or 'unknown'}")
        html = response.read(max_chars * 4).decode("utf-8", errors="replace")

    parser = _ReadableTextParser()
    parser.feed(html)
    text = parser.text[:max_chars]
    if not text:
        raise ValueError("No readable page text found")
    return parser.title, text


def _clean(value: str) -> str:
    value = re.sub(r"\s+", " ", value)
    return value.strip()
