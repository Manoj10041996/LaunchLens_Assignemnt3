# Submission - Assignment 3

**Student(s):** _TODO: your name(s)_
**GitHub repo:** _TODO: https://github.com/…_
**Demo video (≥2 min):** _TODO: Loom/YouTube URL or path to committed file_
**Presentation / slides:** _TODO: link to PDF/PPT/Google Slides_

---

## 1. LaunchLens in your words (2-3 sentences)

LaunchLens is a CLI chat agent that takes a founder's product idea and researches it live: it pulls demand signals from SerpApi (Google Trends, Shopping, News) and supply signals from Oxylabs (Amazon search, pricing, product/reviews), then fuses both into one LLM reasoning pass that weighs demand momentum against marketplace saturation and pricing room. The result is a Go / No-Go / Niche verdict with reasoning, and the conversation keeps going with memory of earlier turns.

---

## 2. Concept map - where each required concept lives

| Concept | File | Function / node | Line(s) | One-line note |
|---------|------|-----------------|---------|---------------|
| Graph & state | `src/launchlens/state.py` | `LaunchLensCust` | 6-31 | Typed Pydantic state; `messages` uses an `operator.add` reducer |
| Graph & state | `src/launchlens/graph.py` | `build_graph()` | 40-83 | Clean `START` → `END` wiring |
| Fan-out (parallel) | `src/launchlens/graph.py` | `route_intent()` | 24-35 | Returns `["demand","supply","news"]` to fan out for a full report |
| Fan-out (parallel) | `src/launchlens/graph.py` | `add_conditional_edges` + merge edges | 57-67 | All 3 branches run concurrently, merge into `agent` |
| Routing (conditional edges) | `src/launchlens/nodes/router_node.py` | `router_node()` | 8-35 | LLM classifies intent: demand / pricing / reviews / full_report / followup / chitchat |
| Agent node + tools | `src/launchlens/nodes/agent_node.py` | `agent_node()` | 20, 71-88 | `bind_tools` + agent↔tools loop, max 5 iterations |
| Short-term memory (checkpointer + summarization) | `src/launchlens/graph.py` | `SqliteSaver` via `build_graph()` | 5, 73-77 | Checkpointer keyed by `thread_id` |
| Short-term memory (checkpointer + summarization) | `src/launchlens/nodes/summarize_node.py` | `summarize_node()` | 5-21 | Compresses history once `len(messages) > 7`; verified by direct test with synthetic message lists |

---

## 3. Data sources used

- **SerpApi engine(s):** Google Trends, Google Shopping, Google News — demand momentum, cross-retailer pricing, and market/competitor events respectively (`tools/serpapi_tools.py`).
- **Oxylabs source(s):** `amazon_search`, `amazon_pricing`, `amazon_product` — marketplace listings, competing offers, and full product detail + reviews (`tools/oxylabs_tools.py`).
- **How they combine:** `agent_node` feeds pre-fetched demand + supply + news data into one LLM prompt that reasons about the demand/supply gap, pricing opportunity, and competition before `verdict_node` converts that analysis into a Go/No-Go/Niche call.
- **Live vs mocked:** _TODO: confirm — code always makes real API calls (no mock-fixture path), but state here whether your recorded demo used live keys for both providers._

---

## 4. How to run

```bash
cd LaunchLens
python -m venv .venv && .venv\Scripts\activate
pip install -e .
cp .env.example .env   # fill in ANTHROPIC_API_KEY, SERPAPI_API_KEY, OXYLABS_USERNAME/PASSWORD
python main.py
```

---

## 5. Demo script (the prompts in your recording)

1. I want to launch a stainless steel water bottle in India under ₹1500 — is it worth it?
2. What's the demand trend for resistance bands in the US?
3. What are sellers pricing wireless earbuds at right now?
4. What do customers complain about in bamboo toothbrushes?
5. What about positioning it as a premium gifting product instead? *(followup — exercises memory)*

_TODO: replace with the exact prompts used in your recorded video, if different._

---

## 6. Bonus attempted (if any)

**Polished UI/API layer (FastAPI + web UI), per RUBRIC.md's bonus list (+ up to 3).** `src/launchlens/api.py` wraps the same LangGraph `graph` used by the CLI with a `POST /chat` + `GET /health` REST API (no logic duplicated), and `web/index.html` is a responsive single-page chat UI with color-coded Go/No-Go/Niche badges, served by the same FastAPI app. Containerized via `Dockerfile` + `docker-compose.yml`. Verified working end-to-end outside Docker (fresh query, followup reusing the same `thread_id`, chitchat path) — _TODO: confirm Docker container build/run once verified._

---

## 7. Known limitations / what I'd do next

- `thread_id` is generated fresh every process start (`main.py:36`), so memory persists across turns within a session but not across restarts of the CLI — resuming a prior session would need the same `thread_id` persisted and re-supplied.
- `summarize_node` compresses the conversation into a `summary` string once it exceeds 7 messages, but the underlying `messages` list itself is never trimmed — it keeps growing in the checkpointer and gets re-stringified into the summarization prompt on every subsequent trigger. Works correctly, but isn't fully token-bounded on very long sessions.
- No automated test suite yet; tool error handling is try/except-based and returns slim error dicts rather than crashing, but isn't covered by tests.
- `verdict_node` re-evaluates the verdict fresh on every turn (including followups) from whatever `agent_node` just produced, rather than re-stating the original verdict — so a followup question can occasionally land on a different Go/No-Go/Niche call than the initial turn for the same underlying data.
