# Agentic Profile Matching — LangGraph Recruiting Agent

A conversational, tool-using LangGraph agent that parses a job description, extracts
requirements, searches/ranks resumes via RAG, produces explainable match reports, and
supports iterative refinement plus a multi-round screening funnel (100 → 10 → deep-dive
→ hire/no-hire recommendation).

## Project brief

The agent implements three capability areas:

- **Agent architecture** — a LangGraph `StateGraph` (`matching_agent.py`) tracking
  conversation history, parsed job requirements, and the current candidate shortlist
  through the workflow `Parse JD → Extract Requirements → Search Resumes → Rank
  Candidates → Generate Report → Human Feedback Loop`, plus tools for requirement
  extraction, head-to-head candidate comparison, and interview question generation.
- **Interactive features** — a conversational interface that accepts natural language
  queries ("Find me candidates with React and 3+ years experience", "Compare the top 3
  matches side by side", "Why did John rank higher than Jane?") and iteratively
  re-ranks/explains changes as requirements evolve mid-conversation.
- **Advanced capabilities** — a multi-round screening funnel (initial shortlist → deep-dive
  second round → final hire/no-hire recommendation) with explainability: matched/missing
  requirements, resume excerpts, and improvement suggestions for borderline candidates.

## Setup

```bash
# 1. Create/activate the virtual environment (Python 3.12 via Homebrew)
python3.12 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure your LLM key (OpenRouter, OpenAI-compatible)
cp .env.example .env
# then edit .env and set OPENROUTER_API_KEY (and optionally OPENROUTER_MODEL)
```

Resume search embeddings run **locally** via ChromaDB's default ONNX embedding model —
no embeddings API key is required. Only chat completions (requirement extraction, intent
routing, comparisons, interview questions, deep-dive/final recommendation) call out to
OpenRouter.

## Running it

```bash
source .venv/bin/activate

# CLI chat
python cli.py

# Streamlit chat UI
streamlit run streamlit_app.py

# Tests (structural tests always run; conversation tests need OPENROUTER_API_KEY)
pytest
```

The CLI/Streamlit apps default to [sample_data/job_description.txt](sample_data/job_description.txt)
and the 6 sample resumes in [sample_data/resumes/](sample_data/resumes/).

## Architecture

```
START → parse_jd → extract_requirements → search_resumes → rank_candidates
      → generate_report → human_feedback ⇄ (refine / compare / explain /
        interview questions / advance round / end)
```

- **`agent_state.py`** — `AgentState` TypedDict threaded through every node (messages,
  requirements, candidate pool, shortlist, round, comparison result, recommendation,
  change history).
- **`matching_agent.py`** — builds and compiles the LangGraph `StateGraph`, using
  `interrupt_before=["human_feedback"]` so each user turn resumes exactly at the router
  node instead of re-running the pipeline from `START`.
- **`nodes/`** — one module per graph node (`parse_jd`, `extract_requirements`,
  `search_resumes`, `rank_candidates`, `generate_report`, `human_feedback` (intent
  router), `compare_candidates`, `generate_questions`, `second_round`,
  `final_recommendation`).
- **`agent_tools.py`** — `extract_requirements`, `compare_candidates`,
  `generate_interview_questions` — the new tools for this milestone, backed by the
  OpenRouter LLM.
- **`file_tools.py`** — Milestone 1 file system tools (list/read resumes).
- **`resume_rag.py`** — Milestone 2 semantic search over resumes via a local ChromaDB
  collection.
- **`job_matcher.py`** — Milestone 2 scoring/ranking (must-have/nice-to-have keyword
  matching + years-of-experience heuristic).
- **`config.py`** — loads `.env` and builds the shared `ChatOpenAI` client pointed at
  OpenRouter.
- **`cli.py`** / **`streamlit_app.py`** — chat front-ends over the same compiled graph.
- **`diagrams/state_machine.md`** — Mermaid state diagram (see also section below).
- **`tests/`** — `test_graph_structure.py` (structural, no LLM calls) and
  `test_conversations.py` (6 scripted end-to-end conversation flows, live LLM calls,
  auto-skipped without `OPENROUTER_API_KEY`).

## State machine

See [diagrams/state_machine.md](diagrams/state_machine.md) for the full Mermaid diagram
and instructions to render a PNG from the live compiled graph.

## Demo script (e.g. for recording a walkthrough video)

1. Start either front-end:
   ```bash
   source .venv/bin/activate
   streamlit run streamlit_app.py   # or: python cli.py
   ```
2. For the Streamlit UI, paste in `sample_data/job_description.txt` and click
   **Start screening**. The CLI uses that file by default when you press Enter.
3. Once the initial report appears, drive the conversation with prompts such as:
   - `Find me candidates with React and 3+ years experience` — natural language
     refinement, re-ranks against `jane_doe.txt` (has React).
   - `Compare the top 3 matches side by side` — head-to-head comparison.
   - `Why did John rank higher than Jane?` — explains a ranking using
     `john_smith.txt` / `jane_doe.txt` score breakdowns.
   - `Let's move to the second round.` then `Move to the final round and give
     recommendations.` — advances the multi-round screening funnel.
   - `Generate interview questions for maria_garcia.txt` — targeted interview questions.
   - `quit` — ends the session.

## Test scenarios

Implemented in [tests/test_conversations.py](tests/test_conversations.py):

1. Happy path end-to-end (all 3 rounds → final recommendation)
2. Natural language search refinement ("Find me candidates with React and 3+ years experience")
3. Comparison request ("Compare the top 3 matches side by side")
4. Explain a ranking ("Why did X rank higher than Y?")
5. Mid-conversation criteria change triggering a re-rank
6. Interview question generation for a named candidate
7. Borderline candidate receiving improvement suggestions instead of a flat rejection
