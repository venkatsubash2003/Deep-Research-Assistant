from __future__ import annotations

import os

import streamlit as st

from deep_research_assistant.config import WORKFLOW_STEPS, load_dotenv
from deep_research_assistant.graph import build_graph
from deep_research_assistant.llm import GeminiClient, LLMError, MockLLMClient


st.set_page_config(page_title="Deep Research Assistant", layout="wide")


def main() -> None:
    load_dotenv()

    st.title("Deep Research Assistant")
    st.caption("A LangGraph workflow for search, scraping, credibility analysis, fact extraction, and report writing.")

    with st.sidebar:
        st.header("Workflow")
        for index, step in enumerate(WORKFLOW_STEPS, start=1):
            st.write(f"{index}. {step}")

        st.divider()
        st.header("Settings")
        max_results = st.slider("Links to inspect", min_value=1, max_value=10, value=5)
        use_mock_llm = st.toggle("Use mock LLM", value=False)
        if use_mock_llm:
            st.info("Mock LLM mode is enabled.")
        elif os.getenv("GEMINI_API_KEY"):
            st.success("Gemini API key loaded from environment.")
        else:
            st.warning("Set GEMINI_API_KEY in .env before running with Gemini.")
        model = st.text_input(
            "Gemini model",
            value=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
            disabled=use_mock_llm,
        )

    topic = st.text_input(
        "Research topic",
        placeholder="Example: impact of AI agents on software engineering",
    )

    run_clicked = st.button("Generate report", type="primary", disabled=not topic.strip())

    st.subheader("LangGraph Workflow")
    workflow_container = st.container(border=True)
    workflow_slots = []
    with workflow_container:
        for index, step in enumerate(WORKFLOW_STEPS, start=1):
            workflow_slots.append(st.empty())
            workflow_slots[-1].write(f"{index}. Pending: {step}")

    if not run_clicked:
        return

    try:
        llm = MockLLMClient() if use_mock_llm else GeminiClient(model=model)
    except LLMError as exc:
        st.error(str(exc))
        return

    graph = build_graph()
    initial_state = {"topic": topic.strip(), "max_results": max_results, "llm": llm}
    latest_state = {}

    with st.status("Running research workflow", expanded=True) as status:
        for update in graph.stream(initial_state):
            node_name = next(iter(update))
            latest_state.update(update[node_name])
            _render_workflow_progress(workflow_slots, node_name)
            st.write(_node_message(node_name))
        status.update(label="Research workflow complete", state="complete", expanded=False)

    report = latest_state.get("report", "")
    findings = latest_state.get("findings", [])
    errors = latest_state.get("errors", [])

    if report:
        st.subheader("Report")
        st.markdown(report)
        st.download_button(
            "Download markdown report",
            data=report,
            file_name="deep_research_report.md",
            mime="text/markdown",
        )

    if findings:
        st.subheader("Source Findings")
        for finding in findings:
            with st.expander(f"{finding['title']} - credibility {finding['credibility_score']}/100"):
                st.write(finding["url"])
                st.write(finding["credibility_rationale"])
                st.write(finding["summary"])
                st.write("Facts")
                for fact in finding["facts"]:
                    st.write(f"- {fact}")

    if errors:
        st.subheader("Collection Errors")
        for error in errors:
            st.warning(error)


def _render_workflow_progress(slots: list, current_node: str) -> None:
    completed_count = {
        "fetch_links": 1,
        "scrape_link": 3,
        "evaluate_and_summarize": 6,
        "advance_link": 6,
        "build_report": 7,
    }.get(current_node, 0)

    for index, slot in enumerate(slots, start=1):
        if index < completed_count:
            status = "Complete"
        elif index == completed_count:
            status = "Running"
        else:
            status = "Pending"
        slot.write(f"{index}. {status}: {WORKFLOW_STEPS[index - 1]}")


def _node_message(node_name: str) -> str:
    messages = {
        "fetch_links": "Fetched search results from DuckDuckGo.",
        "scrape_link": "Scraped the current source.",
        "evaluate_and_summarize": "Evaluated credibility and extracted facts.",
        "advance_link": "Advanced to the next source.",
        "build_report": "Built the final report.",
    }
    return messages.get(node_name, f"Completed {node_name}.")


if __name__ == "__main__":
    main()
