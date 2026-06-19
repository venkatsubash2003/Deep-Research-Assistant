from __future__ import annotations

import os
from pathlib import Path


WORKFLOW_STEPS = [
    "Fetch links from DuckDuckGo",
    "Loop through each link",
    "Scrape content from each link",
    "Feed scraped content to the LLM",
    "Evaluate source credibility",
    "Summarize source facts",
    "Build the final report",
]


def load_dotenv(path: str | Path = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
