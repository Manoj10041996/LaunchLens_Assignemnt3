from launchlens.state import LaunchLensCust


def chitchat_node(state: LaunchLensCust) -> dict:
    if state.product_topic:
        reply = (f"Happy to keep chatting about {state.product_topic}. Ask about "
                  f"demand, pricing, competition, or say \"why\" for more detail "
                  f"on the last verdict.")
    else:
        reply = ("Hi! Tell me about a product or business idea you're considering "
                  "launching, and I'll research demand, competition, and pricing to "
                  "give you a Go / No-Go / Niche verdict.")

    return {"analysis": reply, "verdict": None, "verdict_reasoning": None}
