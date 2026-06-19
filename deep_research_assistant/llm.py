from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib import request
from urllib.error import HTTPError, URLError


class LLMError(RuntimeError):
    """Raised when the LLM provider cannot complete a request."""


class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
        if not self.api_key:
            raise LLMError(
                "Missing GEMINI_API_KEY. Create a free key in Google AI Studio and set it in your environment."
            )

    def generate(self, prompt: str, *, temperature: float = 0.2) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise LLMError(f"Gemini API error {exc.code}: {detail}") from exc
        except URLError as exc:
            raise LLMError(f"Could not reach Gemini API: {exc.reason}") from exc

        try:
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"Unexpected Gemini API response: {data}") from exc


class MockLLMClient:
    """Deterministic fallback for local smoke tests without an API key."""

    def generate(self, prompt: str, *, temperature: float = 0.2) -> str:
        if "Return only valid JSON" in prompt and "Scraped content:" in prompt:
            source_text = _extract_between(prompt, "Scraped content:", "Evaluate the source credibility")
            facts = _sentences(source_text, limit=4)
            return json.dumps(
                {
                    "credibility_score": 55,
                    "credibility_rationale": "Mock assessment based on visible source text only.",
                    "facts": facts,
                    "summary": "Mock summary generated without calling an external LLM.",
                }
            )
        topic = _extract_between(prompt, "Topic:", "Analyzed source findings:") or "Research Topic"
        errors = _extract_between(prompt, "Collection errors:", "Build a markdown report with:") or "None"
        return f"""# Research Report: {topic.strip()}

Mock report generated without calling an external LLM. Run without `--mock-llm` and set `GEMINI_API_KEY` for a full synthesized report.

## Collection Errors

{errors.strip()}
"""


def parse_json_object(text: str) -> dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def _sentences(text: str, *, limit: int) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [part[:220] for part in parts if len(part) > 40][:limit]


def _extract_between(text: str, start: str, end: str) -> str:
    start_index = text.find(start)
    if start_index == -1:
        return ""
    start_index += len(start)
    end_index = text.find(end, start_index)
    if end_index == -1:
        return text[start_index:]
    return text[start_index:end_index]
