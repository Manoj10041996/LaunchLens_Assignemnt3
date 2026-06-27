import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, ToolMessage
from launchlens.state import LaunchLensCust
from launchlens.tools.serpapi_tools import fetch_google_trends, fetch_google_shopping, fetch_google_news
from launchlens.tools.oxylabs_tools import fetch_amazon_search, fetch_amazon_pricing, fetch_amazon_product

llm = ChatAnthropic(model="claude-haiku-4-5-20251001")

tools = [
    fetch_google_trends,
    fetch_google_shopping,
    fetch_google_news,
    fetch_amazon_search,
    fetch_amazon_pricing,
    fetch_amazon_product,
]

tool_map = {t.name: t for t in tools}
llm_with_tools = llm.bind_tools(tools)


def agent_node(state: LaunchLensCust) -> dict:
    product = state.product_topic
    query = state.user_query
    demand = state.demand_data or {}
    supply = state.supply_data or {}
    news = state.news_data or {}
    summary = state.summary or ""

    context = f"""Product: {product}
{f"Previous conversation summary: {summary}" if summary else ""}

Pre-fetched market data:
DEMAND (Google Trends + Shopping):
{json.dumps(demand, default=str)[:2000]}

SUPPLY (Amazon Search + Pricing + Product):
{json.dumps(supply, default=str)[:2000]}

NEWS:
{json.dumps(news, default=str)[:1000]}"""

    if state.intent == "followup":
        system_prompt = f"""You are a senior market research analyst continuing a conversation with a founder.

{context}

The founder's follow-up question: "{query}"

Answer in 3-5 plain sentences, like a text message reply — no headers, no bold section labels, no "bottom line", no bullet points or markdown structure of any kind. If the question is broad or informal (e.g. "why", "explain"), assume it means "why did the previous verdict come out the way it did" and answer that directly — do not ask the founder to clarify. Use the pre-fetched data and previous summary — call a tool only if you genuinely need fresh data to answer."""
    else:
        system_prompt = f"""You are a senior market research analyst specializing in e-commerce product launches.

{context}

The founder asked: "{query}"

Analyze the data and give a concise launch analysis (aim for 150-250 words total) covering:
1. Demand vs Supply gap
2. Pricing opportunity
3. Competition intensity
4. Differentiation angle
5. Key risks

Be specific and cite real data points, but stay tight — plain prose, no headers, no tables, no emoji, medium length, readable in under a minute. You may call tools if you need additional data."""

    messages = [HumanMessage(content=system_prompt)]

    # ── Agent ↔ Tools loop (max 5 iterations) ────────────────────────────────
    response = None
    for _ in range(5):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tool_call in response.tool_calls:
            try:
                result = tool_map[tool_call["name"]].invoke(tool_call["args"])
            except Exception as e:
                result = {"error": str(e)}

            messages.append(ToolMessage(
                content=json.dumps(result, default=str),
                tool_call_id=tool_call["id"],
            ))

    return {
        "analysis": response.content if response else "",
        "messages": messages,
    }
