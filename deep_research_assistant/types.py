from __future__ import annotations

from typing import Any, TypedDict


class SearchResult(TypedDict):
    title: str
    url: str
    snippet: str


class SourceFinding(TypedDict):
    title: str
    url: str
    credibility_score: int
    credibility_rationale: str
    facts: list[str]
    summary: str


class ResearchState(TypedDict, total=False):
    topic: str
    max_results: int
    links: list[SearchResult]
    current_index: int
    scraped_title: str
    scraped_url: str
    scraped_text: str
    findings: list[SourceFinding]
    errors: list[str]
    report: str
    llm: Any
