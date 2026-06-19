from __future__ import annotations

import json

from langgraph.graph import END, START, StateGraph

from .llm import MockLLMClient, parse_json_object
from .scrape import scrape_url
from .search import duckduckgo_search
from .types import ResearchState, SourceFinding


def build_graph():
    graph = StateGraph(ResearchState)
    graph.add_node("fetch_links", fetch_links)
    graph.add_node("scrape_link", scrape_link)
    graph.add_node("evaluate_and_summarize", evaluate_and_summarize)
    graph.add_node("advance_link", advance_link)
    graph.add_node("build_report", build_report)

    graph.add_edge(START, "fetch_links")
    graph.add_conditional_edges(
        "fetch_links",
        has_links,
        {"continue": "scrape_link", "report": "build_report"},
    )
    graph.add_edge("scrape_link", "evaluate_and_summarize")
    graph.add_edge("evaluate_and_summarize", "advance_link")
    graph.add_conditional_edges(
        "advance_link",
        has_more_links,
        {"continue": "scrape_link", "report": "build_report"},
    )
    graph.add_edge("build_report", END)
    return graph.compile()


def fetch_links(state: ResearchState) -> ResearchState:
    topic = state["topic"]
    max_results = state.get("max_results", 5)
    try:
        links = duckduckgo_search(topic, max_results=max_results)
        return {
            **state,
            "links": links,
            "current_index": 0,
            "findings": [],
            "errors": [],
        }
    except Exception as exc:
        return {
            **state,
            "links": [],
            "current_index": 0,
            "findings": [],
            "errors": [f"DuckDuckGo search failed: {exc}"],
        }


def scrape_link(state: ResearchState) -> ResearchState:
    link = state["links"][state["current_index"]]
    try:
        title, text = scrape_url(link["url"])
        return {
            **state,
            "scraped_title": title or link["title"],
            "scraped_url": link["url"],
            "scraped_text": text,
        }
    except Exception as exc:
        errors = state.get("errors", []) + [f"Scrape failed for {link['url']}: {exc}"]
        return {
            **state,
            "scraped_title": link["title"],
            "scraped_url": link["url"],
            "scraped_text": "",
            "errors": errors,
        }


def evaluate_and_summarize(state: ResearchState) -> ResearchState:
    text = state.get("scraped_text", "")
    if not text:
        return state

    llm = state.get("llm") or MockLLMClient()
    prompt = f"""
You are a careful research analyst.

Topic:
{state["topic"]}

Source title:
{state.get("scraped_title", "")}

Source URL:
{state.get("scraped_url", "")}

Scraped content:
{text}

Evaluate the source credibility and summarize facts relevant to the topic.
Use only the provided source content. Do not invent facts.

Return only valid JSON with this exact schema:
{{
  "credibility_score": 0-100,
  "credibility_rationale": "short explanation",
  "facts": ["fact 1", "fact 2", "fact 3"],
  "summary": "short source summary"
}}
""".strip()

    try:
        raw = llm.generate(prompt, temperature=0.1)
        parsed = parse_json_object(raw)
        finding: SourceFinding = {
            "title": state.get("scraped_title", ""),
            "url": state.get("scraped_url", ""),
            "credibility_score": _score(parsed.get("credibility_score", 0)),
            "credibility_rationale": str(parsed.get("credibility_rationale", "")).strip(),
            "facts": _string_list(parsed.get("facts", [])),
            "summary": str(parsed.get("summary", "")).strip(),
        }
        return {**state, "findings": state.get("findings", []) + [finding]}
    except Exception as exc:
        errors = state.get("errors", []) + [
            f"LLM analysis failed for {state.get('scraped_url', '')}: {exc}"
        ]
        return {**state, "errors": errors}


def advance_link(state: ResearchState) -> ResearchState:
    return {**state, "current_index": state.get("current_index", 0) + 1}


def build_report(state: ResearchState) -> ResearchState:
    findings = state.get("findings", [])
    llm = state.get("llm") or MockLLMClient()
    source_bundle = json.dumps(findings, indent=2)
    errors = "\n".join(f"- {error}" for error in state.get("errors", [])) or "None"
    prompt = f"""
You are a deep research assistant writing a concise, citation-friendly report.

Topic:
{state["topic"]}

Analyzed source findings:
{source_bundle}

Collection errors:
{errors}

Build a markdown report with:
- Title
- Executive summary
- Key facts
- Credibility assessment
- Source-by-source notes with URLs
- Gaps and caveats

Use only the analyzed findings. Preserve source URLs beside claims where possible.
""".strip()

    try:
        report = llm.generate(prompt, temperature=0.2)
    except Exception as exc:
        report = _fallback_report(state, f"Report synthesis failed: {exc}")
    return {**state, "report": report}


def has_links(state: ResearchState) -> str:
    return "continue" if state.get("links") else "report"


def has_more_links(state: ResearchState) -> str:
    return "continue" if state.get("current_index", 0) < len(state.get("links", [])) else "report"


def _fallback_report(state: ResearchState, reason: str) -> str:
    lines = [f"# Research Report: {state['topic']}", "", reason, ""]
    for finding in state.get("findings", []):
        lines.extend(
            [
                f"## {finding['title']}",
                f"URL: {finding['url']}",
                f"Credibility: {finding['credibility_score']}/100",
                finding["summary"],
                "",
                "Facts:",
                *[f"- {fact}" for fact in finding["facts"]],
                "",
            ]
        )
    if state.get("errors"):
        lines.extend(["## Errors", *[f"- {error}" for error in state["errors"]]])
    return "\n".join(lines)


def _score(value: object) -> int:
    try:
        return max(0, min(100, int(value)))
    except (TypeError, ValueError):
        return 0


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]
