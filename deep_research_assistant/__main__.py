from __future__ import annotations

import argparse
import os
from pathlib import Path

from .graph import build_graph
from .llm import GeminiClient, MockLLMClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LangGraph deep research assistant.")
    parser.add_argument("topic", help="Research topic to investigate.")
    parser.add_argument("--max-results", type=int, default=5, help="Number of DuckDuckGo links to inspect.")
    parser.add_argument("--output", help="Optional markdown file path for the final report.")
    parser.add_argument("--mock-llm", action="store_true", help="Run without a Gemini API call.")
    args = parser.parse_args()

    _load_dotenv()
    llm = MockLLMClient() if args.mock_llm else GeminiClient()
    app = build_graph()
    final_state = app.invoke(
        {
            "topic": args.topic,
            "max_results": args.max_results,
            "llm": llm,
        }
    )

    report = final_state.get("report", "")
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
        print(f"Report written to {output}")
    else:
        print(report)


def _load_dotenv() -> None:
    path = Path(".env")
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


if __name__ == "__main__":
    main()
