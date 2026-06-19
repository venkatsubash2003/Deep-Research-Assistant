# Deep Research Assistant with LangGraph

An end-to-end research assistant that follows this workflow:

1. Fetch links from DuckDuckGo.
2. Loop through each link.
3. Scrape content from each link.
4. Send the scraped content to a free-tier LLM.
5. Evaluate credibility.
6. Summarize facts.
7. Build a final report with citations.

The app uses LangGraph for workflow orchestration and the Gemini Developer API as the default LLM provider. Google AI Studio currently offers a free Gemini API tier with free input/output tokens for eligible models. Get an API key from:

https://aistudio.google.com/app/apikey

## Setup

```bash
source venv/bin/activate
cp .env.example .env
```

Edit `.env` and set:

```bash
GEMINI_API_KEY=your_api_key_here
```

The default model is `gemini-3.1-flash-lite`. You can override it:

```bash
GEMINI_MODEL=gemini-3.5-flash
```

## LangGraph Workflow

```text
START
  -> fetch_links
     -> scrape_link
     -> evaluate_and_summarize
     -> advance_link
        -> scrape_link again when more links remain
        -> build_report when all links are processed
  -> END
```

The workflow maps to the requested research process:

1. Fetch links from DuckDuckGo.
2. Loop through each link.
3. Scrape content from each link.
4. Feed scraped content to the LLM.
5. Evaluate source credibility.
6. Summarize source facts.
7. Build the final report.

## Run the Streamlit App

```bash
source venv/bin/activate
python -m streamlit run streamlit_app.py
```

The Streamlit UI lets you enter a topic, choose how many links to inspect, and watch the LangGraph workflow progress before the final report is displayed. The Gemini API key is loaded from `.env` or your shell environment and is not shown in the UI.

If `streamlit run streamlit_app.py` uses Anaconda instead of this project's virtual environment, run the command above with `python -m streamlit`. You can confirm the active interpreter with:

```bash
which python
python -c "import langgraph; print(langgraph.__version__)"
```

## Run the CLI

```bash
source venv/bin/activate
python -m deep_research_assistant "impact of AI agents on software engineering" --max-results 5
```

Save the report to a file:

```bash
python -m deep_research_assistant "renewable energy storage trends" --max-results 6 --output reports/storage.md
```

For a no-API smoke test, use mock mode:

```bash
python -m deep_research_assistant "LangGraph tutorials" --mock-llm --max-results 2
```

## Project Structure

```text
deep_research_assistant/
  __main__.py      CLI entry point
  config.py        Shared environment loading and workflow labels
  graph.py         LangGraph workflow
  llm.py           Gemini client and mock client
  search.py        DuckDuckGo HTML search
  scrape.py        Web page scraping and text extraction
  types.py         Shared state and data shapes
streamlit_app.py   Streamlit user interface
```

## Notes

- The assistant does not use paid search APIs.
- Some sites block scraping; those URLs are recorded in the report under errors.
- Free API tiers can change. Check the Gemini API pricing page before relying on it for production:

https://ai.google.dev/gemini-api/docs/pricing
