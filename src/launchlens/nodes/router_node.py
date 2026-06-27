from launchlens.state import LaunchLensCust
from langchain_anthropic import ChatAnthropic

llm = ChatAnthropic(model="claude-haiku-4-5-20251001")

VALID_INTENTS = ["demand", "pricing", "reviews", "full_report", "followup", "chitchat"]

def router_node(state: LaunchLensCust):
    user_query = state.user_query
    has_prior_result = bool(state.verdict or state.analysis)

    prompt = f"""You are a routing assistant. Classify the user query into exactly one of:
- demand: user wants market demand or trends
- pricing: user wants pricing data
- reviews: user wants product reviews
- full_report: user wants a brand-new complete market analysis
- followup: user is asking about results already given earlier in this conversation
- chitchat: a greeting, small talk, thanks, or anything not asking for product research or evaluation

{"A verdict and analysis already exist earlier in this conversation." if has_prior_result else "This is the first question in the conversation — nothing has been analyzed yet."}

If a prior result already exists and the query is short, reactive, or references it ("why", "explain", "what about X instead", "also give me..."), classify as followup — even if the query happens to contain words like "analysis" or "report".

Reply with ONLY one word from the list above.

Query: {user_query}"""

    result = llm.invoke(prompt)
    intent = result.content.strip().lower()

    # fallback if LLM returns unexpected value
    if intent not in VALID_INTENTS:
        intent = "full_report"

    return {"intent": intent}