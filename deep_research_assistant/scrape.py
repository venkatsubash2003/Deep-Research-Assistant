from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib import request


SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "form"}
TEXT_BREAK_TAGS = {"article", "main", "section", "p", "div", "li", "h1", "h2", "h3", "h4"}


class _ReadableTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.description = ""
        self._title_parts: list[str] = []
        self._text_parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): value or "" for key, value in attrs}
        if tag in SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = attrs_dict.get("name", "").lower()
            prop = attrs_dict.get("property", "").lower()
            if name == "description" or prop == "og:description":
                self.description = _clean(attrs_dict.get("content", ""))
        elif tag in TEXT_BREAK_TAGS and self._skip_depth == 0:
            self._text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag == "title":
            self._in_title = False
            self.title = _clean(" ".join(self._title_parts))
        elif tag in TEXT_BREAK_TAGS and self._skip_depth == 0:
            self._text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        elif self._skip_depth == 0:
            cleaned = _clean(data)
            if len(cleaned) >= 3:
                self._text_parts.append(cleaned)

    @property
    def text(self) -> str:
        lines = []
        for line in "\n".join(self._text_parts).splitlines():
            cleaned = _clean(line)
            if len(cleaned) >= 25:
                lines.append(cleaned)
        return "\n".join(_dedupe(lines))


def scrape_url(url: str, *, max_chars: int = 12000, max_download_bytes: int = 2_000_000) -> tuple[str, str]:
    req = request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with request.urlopen(req, timeout=30) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            raise ValueError(f"Unsupported content type: {content_type or 'unknown'}")
        raw_html = response.read(max_download_bytes + 1)
        html = raw_html[:max_download_bytes].decode(_charset(content_type), errors="replace")

    parser = _ReadableTextParser()
    parser.feed(html)
    text = parser.text or parser.description
    text = text[:max_chars]
    if not text:
        raise ValueError("No readable page text found")
    return parser.title, text


def _clean(value: str) -> str:
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _charset(content_type: str) -> str:
    match = re.search(r"charset=([\w.-]+)", content_type, re.IGNORECASE)
    return match.group(1) if match else "utf-8"


def _dedupe(lines: list[str]) -> list[str]:
    seen = set()
    unique = []
    for line in lines:
        normalized = line.lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(line)
    return unique
