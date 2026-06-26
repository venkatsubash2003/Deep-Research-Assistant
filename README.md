<div align="center">

# 🔬 Deep Research Assistant

### *Powered by LangGraph × Gemini*

[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-6C63FF?style=for-the-badge&logo=python&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![Gemini](https://img.shields.io/badge/Gemini-Free_Tier-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://aistudio.google.com/app/apikey)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)

*An end-to-end AI research pipeline — search, scrape, evaluate, and synthesize into a polished report with citations.*

</div>

---

## ⚡ LangGraph Workflow

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   START                                                             │
│     │                                                               │
│     ▼                                                               │
│  ┌──────────────┐                                                   │
│  │ fetch_links  │  ── DuckDuckGo search → collect URLs             │
│  └──────┬───────┘                                                   │
│         │                                                           │
│         ▼                                                           │
│  ┌──────────────┐                                                   │
│  │ scrape_link  │  ── Extract text & metadata from each page       │
│  └──────┬───────┘                                                   │
│         │                                                           │
│         ▼                                                           │
│  ┌────────────────────────┐                                         │
│  │ evaluate_and_summarize │  ── LLM: credibility score + facts     │
│  └──────────┬─────────────┘                                         │
│             │                                                       │
│             ▼                                                       │
│  ┌──────────────────┐                                               │
│  │  advance_link    │                                               │
│  └────┬─────────────┘                                               │
│       │                                                             │
│       ├── more links? ──► scrape_link (loop)                       │
│       │                                                             │
│       └── all done?  ──► build_report ──► END                      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

| Stage | Node | What Happens |
|:-----:|------|--------------|
| 🔍 | **`fetch_links`** | Queries DuckDuckGo and collects source URLs |
| 🌐 | **`scrape_link`** | Downloads and extracts clean text from each page |
| 🧠 | **`evaluate_and_summarize`** | LLM scores credibility and pulls key facts |
| 🔄 | **`advance_link`** | Routes to next link or triggers final report |
| 📄 | **`build_report`** | Assembles findings into a cited Markdown report |

---

## 🚀 Quick Start

**1 — Clone & activate your environment**

```bash
source venv/bin/activate
cp .env.example .env
```

**2 — Add your Gemini API key**

```bash
# .env
GEMINI_API_KEY=your_api_key_here
```

> 🔑 Get a free key at [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

**3 — (Optional) Override the model**

```bash
GEMINI_MODEL=gemini-3.5-flash   # default: gemini-3.1-flash-lite
```

---

## 🖥️ Streamlit UI

```bash
source venv/bin/activate
python -m streamlit run streamlit_app.py
```

Enter a topic, choose how many links to inspect, and watch the workflow progress in real time before the final report is displayed.

> **Tip:** If `streamlit run` picks up Anaconda instead of your venv, use `python -m streamlit run` and verify with:
> ```bash
> which python
> python -c "import langgraph; print(langgraph.__version__)"
> ```

---

## ⌨️ CLI Usage

**Basic research**

```bash
python -m deep_research_assistant "impact of AI agents on software engineering" --max-results 5
```

**Save report to file**

```bash
python -m deep_research_assistant "renewable energy storage trends" \
  --max-results 6 \
  --output reports/storage.md
```

**Smoke test (no API key needed)**

```bash
python -m deep_research_assistant "LangGraph tutorials" --mock-llm --max-results 2
```

---

## 🗂️ Project Structure

```
deep_research_assistant/
├── __main__.py      ← CLI entry point
├── config.py        ← Environment loading & workflow labels
├── graph.py         ← LangGraph workflow definition
├── llm.py           ← Gemini client + mock client
├── search.py        ← DuckDuckGo HTML search
├── scrape.py        ← Web scraping & text extraction
└── types.py         ← Shared state & data shapes

streamlit_app.py     ← Streamlit user interface
```

---

## 📝 Notes

- **No paid search APIs** — DuckDuckGo only.
- **Scraping errors** — Blocked URLs are noted in the report under *Errors* rather than silently skipped.
- **Free tier limits** — Gemini's free tier can change. Check pricing before production use:
  [ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing)

---

<div align="center">

Made with 🤖 LangGraph · Gemini · Streamlit

</div>
