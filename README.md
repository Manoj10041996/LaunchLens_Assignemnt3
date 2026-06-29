# LaunchLens

A conversational LangGraph agent for founders. Describe a product idea in plain English, and LaunchLens fuses live **demand** signals (Google Trends, Shopping, News via SerpApi) with live **supply** signals (Amazon search, pricing, product data via Oxylabs) into a single **Go / No-Go / Niche** verdict — then keeps chatting with memory of the conversation.

> Built for *Assignment 3 — Build LaunchLens* (LangGraph for Production AI Agents).

**Contents:** [Setup](#setup) · [Concept map](#concept-map) · [Demo script](#demo-script) · [How this scales](#how-this-scales) · [Bonus: FastAPI backend](#bonus-fastapi-backend)

---

## Setup

Requires Python 3.13.

```bash
# from the LaunchLens/ directory
uv sync                         # installs the exact locked deps from uv.lock
cp .env.example .env            # then fill in real keys below
uv run python main.py
```

Without `uv`:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -e .
cp .env.example .env
python main.py
```

### Required keys (`.env`)

| Key | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | https://console.anthropic.com/ |
| `SERPAPI_API_KEY` | https://serpapi.com/ (free tier ~250 searches/month) |
| `OXYLABS_USERNAME` / `OXYLABS_PASSWORD` | https://oxylabs.io/ |

Never commit `.env` — only `.env.example` (placeholders) is tracked.

---

## Concept map

The 5 required LangGraph concepts, each mapped to exact code:

| # | Concept | Where it lives |
|---|---------|-----------------|
| 1 | **Graph construction & state** | Typed state: [`state.py:6-31`](src/launchlens/state.py) — Pydantic `LaunchLensCust`, `messages` uses an `operator.add` reducer. Wiring: [`graph.py:40-83`](src/launchlens/graph.py) — `build_graph()`, clean `START → … → END`. |
| 2 | **Fan-out (parallel)** | [`graph.py:24-35`](src/launchlens/graph.py) — `route_intent()` returns `["demand","supply","news"]` for a full report. [`graph.py:57-67`](src/launchlens/graph.py) — `add_conditional_edges` registers all 3 branches; they run concurrently and merge into `agent`. |
| 3 | **Routing (conditional edges)** | [`router_node.py:8-35`](src/launchlens/nodes/router_node.py) — LLM classifies intent into demand / pricing / reviews / full_report / followup / chitchat, aware of whether a prior result already exists in the conversation. |
| 4 | **Agent node + tools** | [`agent_node.py:20`](src/launchlens/nodes/agent_node.py) — `llm.bind_tools(tools)`. [`agent_node.py:71-88`](src/launchlens/nodes/agent_node.py) — agent↔tools loop, max 5 iterations. Tools: [`serpapi_tools.py`](src/launchlens/tools/serpapi_tools.py), [`oxylabs_tools.py`](src/launchlens/tools/oxylabs_tools.py) — 6 `@tool`-wrapped functions returning slim JSON. |
| 5 | **Short-term memory** | Checkpointer: [`graph.py:76-77`](src/launchlens/graph.py) — `SqliteSaver`, wired via `builder.compile(checkpointer=...)`. Summarization: [`summarize_node.py:5-21`](src/launchlens/nodes/summarize_node.py) — compresses history once `len(messages) > 7`. |

[`chitchat_node`](src/launchlens/nodes/chitchat_node.py) handles greetings and small talk by routing straight to `END`, skipping `agent`/`verdict` so a casual message never gets a forced Go/No-Go/Niche call.

### Graph diagram

Auto-regenerated on every run from the live compiled graph, so it can't drift out of sync with the code: [`docs/graph.mmd`](docs/graph.mmd) / [`docs/graph.png`](docs/graph.png).

```mermaid
graph TD
    A((START)) --> summarize
    summarize --> router
    router -.-> demand
    router -.-> supply
    router -.-> news
    router -.-> agent
    router -.-> chitchat
    demand --> agent
    supply --> agent
    news --> agent
    agent --> verdict
    verdict --> Z((END))
    chitchat --> Z
```

---

## Demo script

1. `I want to launch a stainless steel water bottle in India under ₹1500 — is it worth it?` — full report: fan-out across demand/supply/news, fused into a verdict.
2. `What's the demand trend for resistance bands in the US?` — demand-only routing.
3. `What are sellers pricing wireless earbuds at right now?` — pricing intent → supply branch.
4. `What do customers complain about in bamboo toothbrushes?` — reviews intent → supply branch, mined for complaints.
5. `What about positioning it as a premium gifting product instead?` — followup intent, reuses memory of turn 1 via the checkpointer + summary.
6. `exit` — ends the session.

---

## How this scales

- Each session gets its own `thread_id` ([`main.py:27`](main.py)), so the SQLite checkpointer keys conversations independently — concurrent users don't collide.
- All secrets come from environment variables (`.env`, gitignored); nothing is hardcoded. [`config.py`](src/launchlens/config.py) validates required keys at startup and fails fast with a clear message instead of a cryptic error deep in a node.
- The checkpointer is swappable: `SqliteSaver` ([`graph.py:76`](src/launchlens/graph.py)) sits behind the same `checkpointer=` interface LangGraph uses for `PostgresSaver`, so moving to Postgres for multi-instance deployments is a constructor swap, not a redesign. Its connection uses `check_same_thread=False` safely — `SqliteSaver` guards access with its own lock, so concurrent API requests don't race.
- Tools return slimmed JSON (see the `_slim_*` helpers in `tools/`), not raw scrapes, keeping token usage and LLM context bounded.

**Known limitation:** `thread_id` is generated fresh per process start, so memory persists across *turns* within a session but not across *restarts* of the CLI. Resuming a prior session would require persisting and re-supplying the same `thread_id`.

---

## Bonus: FastAPI backend

The CLI ([`main.py`](main.py)) is the required interface. [`src/launchlens/api.py`](src/launchlens/api.py) is an additional layer wrapping the *same* `graph` object with a REST API — no logic duplicated.

| Endpoint | Description |
|---|---|
| `POST /chat` | `{"message": "...", "thread_id": "optional"}` → verdict / analysis / reasoning |
| `GET /health` | Liveness check |

Stateless server-side: each request reads the thread's existing `product_topic` via `graph.get_state()` rather than keeping an in-memory session map, so the checkpointer remains the single source of truth.

```bash
uv run uvicorn launchlens.api:app --host 0.0.0.0 --port 8000
```
