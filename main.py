"""
LaunchLens — CLI chat loop
Usage: python main.py
"""

import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
load_dotenv()  # must be before ALL other imports

from launchlens.config import validate_env
validate_env()

import uuid
from langchain_core.messages import HumanMessage
from launchlens.graph import graph
from launchlens.topic import extract_product_topic


# ── CLI loop ──────────────────────────────────────────────────────────────────

def main():
    print("\nWelcome to LaunchLens - Market Intelligence Agent")
    print("=" * 55)
    print("Ask about any product to get a Go / No-Go / Niche verdict.")
    print("Type 'exit' or 'quit' to stop.\n")

    # One thread_id per session — checkpointer preserves memory across turns
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    product_topic = None  # set on first turn, reused on followups

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        # Extract product topic on first turn; reuse on followups
        if product_topic is None:
            extracted = extract_product_topic(user_input)
            if extracted:
                product_topic = extracted
                print(f"[LaunchLens] Analyzing: {product_topic}\n")
            # If no product detected, still send to graph — router will classify as chitchat

        # Build state input — add HumanMessage so messages accumulate for summarize_node
        state_input = {
            "user_query": user_input,
            "product_topic": product_topic or "",
            "messages": [HumanMessage(content=user_input)],
        }

        try:
            result = graph.invoke(state_input, config=config)

            # ── Print verdict ─────────────────────────────────────────────
            verdict = result.get("verdict", "")
            reasoning = result.get("verdict_reasoning", "")
            analysis = result.get("analysis", "")
            summary = result.get("summary", "")

            if summary:
                print(f"\n[Summarized conversation — {len(result.get('messages', []))} messages so far]")

            print("\n" + "-" * 55)
            if analysis and not verdict:
                print(f"LaunchLens: {analysis}\n")
            elif analysis:
                print(f"Analysis: {analysis}\n")
            if verdict:
                print(f"Verdict: {verdict}")
                if reasoning:
                    print(f"Reasoning: {reasoning}")
            print("-" * 55 + "\n")

        except Exception as e:
            print(f"[Error] {e}\n")


if __name__ == "__main__":
    main()
