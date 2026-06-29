# LaunchLens — Demo Video Script
**Target length: 6–8 minutes**
**What to show on screen: Terminal + VS Code side by side**

---

## SECTION 1 — INTRO (0:00–0:40)

**[Screen: Terminal, app not running yet]**

> "Hi, I'm Manoj. This is LaunchLens — a market intelligence agent I built using LangGraph.
>
> The idea is simple: a founder types a product they want to launch, and LaunchLens automatically fetches real market data from Google Trends, Google Shopping, Amazon, and Google News — then reasons over that data to give a Go, No-Go, or Niche verdict.
>
> It's not a chatbot that makes things up. It actually calls live APIs, runs parallel data fetches, and uses an agent loop to generate a grounded analysis.
>
> Let me show you."

---

## SECTION 2 — LIVE DEMO (0:40–2:40)

**[Run: `python main.py`]**

> "I'll start the app."

**[Type: `I want to launch a stainless steel water bottle in India under 1500 rupees`]**

> "I'm asking LaunchLens to evaluate a product idea. Watch what happens — it first extracts the product topic using an LLM call, then kicks off the graph."
>
> "Behind the scenes, three nodes are running in parallel right now — demand, supply, and news — fetching live data from three different APIs simultaneously. That's the fan-out you'll see in the architecture."

**[Wait for output, then narrate the verdict]**

> "And here's the result. We get a detailed analysis covering demand trends, pricing landscape, competition intensity, and a final verdict — in this case [say whatever verdict came out] — with reasoning backed by real data."

**[Type a followup: `Why did you give that verdict?`]**

> "Now I'll ask a followup. The graph detects this is a followup question — not a new product query — so it skips the data fetch nodes and goes directly to the agent, which answers using the already-fetched data and conversation memory."

**[Show the 3-5 sentence answer]**

> "Clean, direct answer. No re-fetching. That's the intent router doing its job."

**[Type: `hi` or `thanks`]**

> "If I send a greeting, the router classifies it as chitchat and it goes to a dedicated chitchat node that bypasses all the research pipeline and goes straight to END."

---

## SECTION 3 — TECHNICAL ARCHITECTURE (2:40–5:00)

**[Switch to: VS Code or file explorer, open `docs/graph.png`]**

> "Now let me walk you through the architecture."

**[Point at graph image]**

> "This is the actual LangGraph flow — auto-generated from the compiled graph.
>
> Every conversation turn enters at START and goes through 8 nodes."

**Walk through each node — point at each as you say it:**

> **Summarize Node** — "First, the summarize node. After 7 or more messages, it compresses the conversation history into a summary and stores it in state. This keeps the context window from blowing up over a long session."
>
> **Router Node** — "Next is the router. It reads the user query and classifies intent into one of 6 categories: demand, pricing, reviews, full report, followup, or chitchat. This classification controls the entire branch."
>
> **Fan-out** — "For a full report — which is what happens on the first product query — the router returns a list of three nodes. LangGraph executes demand, supply, and news in parallel. That's the fan-out. Demand calls Google Trends and Google Shopping. Supply calls Amazon search, pricing, and product detail. News calls Google News. All three run at the same time."
>
> **Agent Node** — "After all three branches complete, they merge into the agent node. This is where the reasoning happens. The agent gets all the fetched data as context, has access to all 6 tools in case it needs to call something additional, and runs in an agent-tools loop — up to 5 iterations — until it produces a final analysis."
>
> **Verdict Node** — "The verdict node reads the analysis and outputs exactly one of: Go, No-Go, or Niche — with a one-sentence reasoning. No ambiguity."
>
> **Chitchat Node** — "Chitchat routes directly to END, bypassing agent and verdict entirely."

---

## SECTION 4 — STATE WALKTHROUGH (5:00–5:50)

**[Open: `src/launchlens/state.py`]**

> "Let me show you the state — this is the data that flows through every node."
>
> "LaunchLensCust is a Pydantic BaseModel. Every node reads from it and returns a dict with only the fields it changed."

**Point at each field:**

> "`user_query` — what the user typed this turn.
>
> `product_topic` — extracted product name, set once and reused across all turns.
>
> `messages` — this is special. It's annotated with `operator.add`, which means LangGraph automatically accumulates all messages across every node and every turn. That's how conversation memory works without manual merging.
>
> `intent` — set by the router, controls all downstream branching.
>
> `demand_data`, `supply_data`, `news_data` — raw API results stored in state so the agent can read them.
>
> `analysis` — the agent's written analysis.
>
> `verdict` and `verdict_reasoning` — the final Go/No-Go/Niche output."

---

## SECTION 5 — CODE WALKTHROUGH (5:50–7:10)

**[Open: `src/launchlens/graph.py`]**

> "Here's the graph definition. `route_intent` is the function that controls branching. When intent is full_report, it returns a Python list — `['demand', 'supply', 'news']` — and LangGraph automatically fans those out in parallel. That's all it takes."

**[Open: `src/launchlens/nodes/agent_node.py`]**

> "The agent node is the most complex. It builds a message list with the full context — product, pre-fetched data, conversation summary — then runs the LLM in a loop. Each iteration: call LLM, if it returns tool calls execute them, append the ToolMessage, repeat. When the LLM responds with no tool calls, we break and return the final analysis."

**[Open: `src/launchlens/nodes/summarize_node.py`]**

> "Summarize is simple — it only fires when messages exceed 7. It compresses the conversation into a string stored in `state.summary`, which gets injected into the agent's context on future turns."

**[Open: `main.py`]**

> "And the main loop. One thread ID per session gets passed to every `graph.invoke` call as config. The SQLite checkpointer uses that thread ID to persist and replay state across turns — that's how the agent remembers the verdict it gave three messages ago."

---

## SECTION 6 — OUTRO (7:10–7:40)

> "To summarize what's happening under the hood:
>
> LangGraph manages state, routing, parallelism, and memory. The tools are real API calls — SerpApi for Google data, Oxylabs for Amazon. The agent reasons over live data, not fake examples. And the checkpointer gives it memory across a full conversation.
>
> That's LaunchLens. Thanks for watching."

---

## RECORDING CHECKLIST

Before you hit record:

- [ ] Run `python main.py` once before recording to warm up APIs and confirm it works
- [ ] Use a real product query — **"I want to launch a stainless steel water bottle in India under 1500 rupees"** works well
- [ ] Have `docs/graph.png` open and ready to switch to
- [ ] Have VS Code open with these 4 files in tabs: `state.py`, `graph.py`, `agent_node.py`, `main.py`
- [ ] Font size 16+ in terminal and VS Code so it's readable in the recording
- [ ] Use Windows Xbox Game Bar (`Win + G`) or OBS or Loom to record screen + mic

## RECORDING TIPS

- Speak slightly slower than normal — your audience needs time to read the screen
- Don't wait for the API calls in silence — narrate what's happening ("fetching live data now...")
- If you make a mistake, just pause 2 seconds and keep going — easy to trim in edit
- Total runtime target: 6–8 minutes
