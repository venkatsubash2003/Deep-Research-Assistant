from __future__ import annotations

from html.parser import HTMLParser
from urllib import parse, request

from .types import SearchResult


class _DuckDuckGoParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.results: list[SearchResult] = []
        self._in_result_link = False
        self._in_snippet = False
        self._current_href = ""
        self._current_title: list[str] = []
        self._current_snippet: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        css_class = attrs_dict.get("class", "")
        if tag == "a" and "result__a" in css_class:
            self._in_result_link = True
            self._current_href = attrs_dict.get("href", "") or ""
            self._current_title = []
        elif tag in {"a", "div"} and "result__snippet" in css_class:
            self._in_snippet = True
            self._current_snippet = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_result_link:
            title = _clean(" ".join(self._current_title))
            url = _unwrap_duckduckgo_url(self._current_href)
            if title and url and not _already_seen(self.results, url):
                self.results.append({"title": title, "url": url, "snippet": ""})
            self._in_result_link = False
        elif tag in {"a", "div"} and self._in_snippet:
            snippet = _clean(" ".join(self._current_snippet))
            if snippet and self.results and not self.results[-1]["snippet"]:
                self.results[-1]["snippet"] = snippet
            self._in_snippet = False

    def handle_data(self, data: str) -> None:
        if self._in_result_link:
            self._current_title.append(data)
        elif self._in_snippet:
            self._current_snippet.append(data)


def duckduckgo_search(topic: str, *, max_results: int = 5) -> list[SearchResult]:
    query = parse.urlencode({"q": topic})
    url = f"https://duckduckgo.com/html/?{query}"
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
        html = response.read().decode("utf-8", errors="replace")

    parser = _DuckDuckGoParser()
    parser.feed(html)
    return parser.results[:max_results]


def _unwrap_duckduckgo_url(href: str) -> str:
    if not href:
        return ""
    if href.startswith("//"):
        href = "https:" + href
    parsed = parse.urlparse(href)
    params = parse.parse_qs(parsed.query)
    if "uddg" in params:
        return params["uddg"][0]
    return href


def _clean(value: str) -> str:
    return " ".join(value.split())


def _already_seen(results: list[SearchResult], url: str) -> bool:
    return any(result["url"] == url for result in results)
