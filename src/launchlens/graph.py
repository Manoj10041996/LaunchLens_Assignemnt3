import os
import sqlite3
from pathlib import Path
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from launchlens.state import LaunchLensCust
from launchlens.nodes.summarize_node import summarize_node
from launchlens.nodes.router_node import router_node
from launchlens.nodes.demand_node import demand_node
from launchlens.nodes.supply_node import supply_node
from launchlens.nodes.news_node import news_node
from launchlens.nodes.agent_node import agent_node
from launchlens.nodes.verdict_node import verdict_node
from launchlens.nodes.chitchat_node import chitchat_node

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent.parent
DB_PATH = ROOT / os.getenv("CHECKPOINT_DB", "launchlens.db")
DIAGRAM_PATH = ROOT / "docs" / "graph.mmd"


# ── Routing function ──────────────────────────────────────────────────────────

def route_intent(state: LaunchLensCust):
    intent = state.intent
    if intent == "chitchat":
        return "chitchat"
    elif intent == "demand":
        return "demand"
    elif intent in ("pricing", "reviews"):
        return "supply"
    elif intent == "followup":
        return "agent"
    else:  # full_report or unknown → 3-way parallel fan-out
        return ["demand", "supply", "news"]


# ── Graph builder ─────────────────────────────────────────────────────────────

def build_graph():
    builder = StateGraph(LaunchLensCust)

    # ── Nodes ─────────────────────────────────────────────────────────────────
    builder.add_node("summarize", summarize_node)
    builder.add_node("router", router_node)
    builder.add_node("demand", demand_node)
    builder.add_node("supply", supply_node)
    builder.add_node("news", news_node)
    builder.add_node("agent", agent_node)
    builder.add_node("verdict", verdict_node)
    builder.add_node("chitchat", chitchat_node)

    # ── Edges ─────────────────────────────────────────────────────────────────
    builder.add_edge(START, "summarize")
    builder.add_edge("summarize", "router")

    # Conditional routing — dict path_map registers all possible destinations for diagram + execution
    builder.add_conditional_edges(
        "router",
        route_intent,
        {"demand": "demand", "supply": "supply", "news": "news", "agent": "agent", "chitchat": "chitchat"},
    )

    # All fetch branches merge into agent
    builder.add_edge("demand", "agent")
    builder.add_edge("supply", "agent")
    builder.add_edge("news", "agent")

    builder.add_edge("agent", "verdict")
    builder.add_edge("verdict", END)
    builder.add_edge("chitchat", END)  # chitchat bypasses agent + verdict entirely

    # ── Checkpointer (SQLite, Postgres-ready via env) ─────────────────────────
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False is safe here: SqliteSaver guards every access with
    # its own threading.Lock, so concurrent API requests sharing this connection
    # don't race.
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    compiled = builder.compile(checkpointer=checkpointer)

    # ── Save Mermaid diagram on startup ───────────────────────────────────────
    DIAGRAM_PATH.parent.mkdir(parents=True, exist_ok=True)
    DIAGRAM_PATH.write_text(compiled.get_graph().draw_mermaid())

    return compiled


graph = build_graph()


if __name__ == "__main__":
    png = graph.get_graph(xray=True).draw_mermaid_png()
    png_path = ROOT / "docs" / "graph.png"
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with open(png_path, "wb") as f:
        f.write(png)
    print(f"Saved to {png_path}")
