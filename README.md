# LaunchLens 🔭

A conversational LangGraph agent for founders. Describe a product idea in plain English, and LaunchLens fuses live **demand** signals (Google Trends/Shopping/News via SerpApi) with live **supply** signals (Amazon search/pricing/product via Oxylabs) to return a **Go / No-Go / Niche** verdict — then keeps chatting with memory of the conversation.

> Built for "Assignment 3 - Build LaunchLens" (LangGraph for Production AI Agents).

---

## Setup

Requires Python 3.13.

```bash
# from the LaunchLens/ directory
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux

pip install -e .
cp .env.example .env            # then fill in real keys below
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

The 5 required LangGraph concepts, mapped to exact code:

| # | Concept | File | Function / node | Lines |
|---|---------|------|------------------|-------|
| 1 | **Graph construction & state** | [`src/launchlens/state.py`](src/launchlens/state.py) | `LaunchLensCust` (typed state) | 6-31 |
| | | [`src/launchlens/graph.py`](src/launchlens/graph.py) | `build_graph()` — `START`→`END` wiring | 40-83 |
| 2 | **Fan-out (parallel)** | [`src/launchlens/graph.py`](src/launchlens/graph.py) | `route_intent()` returns `["demand","supply","news"]` for a full report | 24-35 |
| | | [`src/launchlens/graph.py`](src/launchlens/graph.py) | `add_conditional_edges` registers all parallel branches, which merge into `agent` | 57-67 |
| 3 | **Routing (conditional edges)** | [`src/launchlens/nodes/router_node.py`](src/launchlens/nodes/router_node.py) | `router_node()` — LLM classifies intent into demand / pricing / reviews / full_report / followup / chitchat | 8-35 |
| 4 | **Agent node + tools** | [`src/launchlens/nodes/agent_node.py`](src/launchlens/nodes/agent_node.py) | `llm.bind_tools(tools)` + agent↔tools loop in `agent_node()` | 20, 71-88 |
| | | [`src/launchlens/tools/serpapi_tools.py`](src/launchlens/tools/serpapi_tools.py), [`oxylabs_tools.py`](src/launchlens/tools/oxylabs_tools.py) | 6 `@tool`-wrapped functions, slim JSON outputs | — |
| 5 | **Short-term memory** | [`src/launchlens/graph.py`](src/launchlens/graph.py) | `SqliteSaver` checkpointer wired via `builder.compile(checkpointer=...)` | 5, 73-77 |
| | | [`src/launchlens/nodes/summarize_node.py`](src/launchlens/nodes/summarize_node.py) | `summarize_node()` — compresses history once `len(messages) > 7` | 5-21 |

`chitchat_node` ([`src/launchlens/nodes/chitchat_node.py`](src/launchlens/nodes/chitchat_node.py)) handles greetings/small talk by routing straight to `END`, skipping `agent`/`verdict` so a casual message never gets a forced Go/No-Go/Niche call.

Graph diagram (auto-regenerated on every run): [`docs/graph.mmd`](docs/graph.mmd) / [`docs/graph.png`](docs/graph.png).

```mermaid
graph TD;
	__start__([__start__]):::first
	summarize(summarize) --> router(router)
	router(router) -.-> demand(demand)
	router(router) -.-> supply(supply)
	router(router) -.-> news(news)
	router(router) -.-> agent(agent)
	router(router) -.-> chitchat(chitchat)
	demand --> agent
	supply --> agent
	news --> agent
	agent --> verdict(verdict)
	verdict --> __end__([__end__]):::last
	chitchat --> __end__
```

---

## Demo script

1. `I want to launch a stainless steel water bottle in India under ₹1500 — is it worth it?` — *full report → fan-out across demand/supply/news, fused into a verdict.*
2. `What's the demand trend for resistance bands in the US?` — *demand-only routing.*
3. `What are sellers pricing wireless earbuds at right now?` — *pricing intent → supply branch.*
4. `What do customers complain about in bamboo toothbrushes?` — *reviews intent → supply branch, mined for complaints.*
5. `What about positioning it as a premium gifting product instead?` — *followup intent, reuses memory of turn 1 via the checkpointer + summary.*
6. `exit` — ends the session.

---

## How this scales

- Each CLI session gets its own `thread_id` (`main.py:36`), so the SQLite checkpointer keys conversations independently — multiple concurrent users don't collide.
- All secrets are read from environment variables (`.env`, gitignored); nothing is hardcoded.
- The checkpointer is swappable: `SqliteSaver` (`graph.py:71`) sits behind the same `checkpointer=` interface LangGraph uses for `PostgresSaver`, so moving to Postgres for multi-instance deployments is a constructor swap, not a redesign.
- Tools return slimmed JSON (see `_slim_*` helpers in `tools/`), not raw scrapes, to keep token usage and LLM context bounded.

**Known limitation:** `thread_id` is generated fresh per process start (`main.py:36`), so memory persists across *turns* within a session but not across *restarts* of the CLI itself. Resuming a previous session would require persisting and re-supplying the same `thread_id`.

---

## Bonus: FastAPI backend + web UI

The CLI (`main.py`) is the required interface; this is an additional layer wrapping the *same* `graph` object with a REST API and a browser-based chat UI — no duplicated logic.

- **API**: [`src/launchlens/api.py`](src/launchlens/api.py) — `POST /chat` (`{"message": "...", "thread_id": "optional"}` → verdict/analysis/reasoning), `GET /health`. Stateless server-side: each request reads the thread's existing `product_topic` via `graph.get_state()` rather than keeping any in-memory session map, so the checkpointer is the single source of truth.
- **UI**: [`web/index.html`](web/index.html) — single-page responsive chat interface (no build step), served by the same FastAPI app at `/`. Color-coded Go/No-Go/Niche verdict badges.

### Run it

```bash
# Option A: Docker
docker compose up --build
# → open http://localhost:8000

# Option B: directly
uv run uvicorn launchlens.api:app --host 0.0.0.0 --port 8000
# → open http://localhost:8000
```
