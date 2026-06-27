import re
from launchlens.state import LaunchLensCust
from langchain_anthropic import ChatAnthropic

llm = ChatAnthropic(model="claude-haiku-4-5-20251001")

def verdict_node(state: LaunchLensCust) -> dict:
    analysis = state.analysis
    product = state.product_topic

    prompt = f"""You are a senior venture analyst with 10+ years evaluating e-commerce product launches in emerging markets.

Product: {product}

Market Research Analysis:
{analysis}

Based on this analysis, make a final launch decision.

Decision criteria:
- Go: Strong demand, manageable competition, clear pricing opportunity
- No-Go: Weak demand, oversaturated market, or no pricing room
- Niche: Moderate demand, works only for a specific segment

Reply in EXACTLY this format (no extra text):
Verdict: Go
Reasoning: <2-3 sentences explaining the decision with specific data points from the analysis>

Verdict must be exactly one of: Go, No-Go, Niche"""

    result = llm.invoke(prompt)
    content = result.content.strip()

    # Extract by label, not line position — the model often inserts a
    # blank line between Verdict and Reasoning despite the format instruction.
    verdict_match = re.search(r"Verdict:\s*(.+)", content)
    reasoning_match = re.search(r"Reasoning:\s*(.+)", content, re.DOTALL)

    verdict = verdict_match.group(1).strip() if verdict_match else ""
    reasoning = reasoning_match.group(1).strip() if reasoning_match else ""

    # fallback if parsing fails
    if verdict not in ["Go", "No-Go", "Niche"]:
        verdict = "Niche"

    return {
        "verdict": verdict,
        "verdict_reasoning": reasoning
    }