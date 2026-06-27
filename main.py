"""
LaunchLens — CLI chat loop
Usage: python main.py
"""

import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
load_dotenv()  # must be before ALL other imports

import uuid
from langchain_anthropic import ChatAnthropic
from launchlens.graph import graph

# ── Extract product topic from raw query ──────────────────────────────────────

_llm = ChatAnthropic(model="claude-haiku-4-5-20251001")


def extract_product_topic(user_query: str) -> str:
    """Extract a short product name/category from the founder's question.
    Returns "" if the query isn't actually about a product/business idea."""
    result = _llm.invoke(
        f"Is this query about a specific product or business idea to launch/evaluate? "
        f"If NOT (e.g. a greeting, small talk, or unrelated question), reply with exactly: NONE\n"
        f"If YES, reply with ONLY the core product name or category in 3-6 words, nothing else.\n\n"
        f"Query: {user_query}"
    )
    topic = result.content.strip()
    return "" if topic.upper() == "NONE" else topic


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
            if not extracted:
                print("Hi! Tell me about a product or business idea you're considering "
                      "launching, and I'll research demand, competition, and pricing to "
                      "give you a Go / No-Go / Niche verdict.\n")
                continue
            product_topic = extracted
            print(f"[LaunchLens] Analyzing: {product_topic}\n")

        # Build state input
        state_input = {
            "user_query": user_input,
            "product_topic": product_topic,
        }

        try:
            result = graph.invoke(state_input, config=config)

            # ── Print verdict ─────────────────────────────────────────────
            verdict = result.get("verdict", "")
            reasoning = result.get("verdict_reasoning", "")
            analysis = result.get("analysis", "")

            print("\n" + "-" * 55)
            if analysis:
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
