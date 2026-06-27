from launchlens.state import LaunchLensCust
from launchlens.tools.serpapi_tools import fetch_google_trends, fetch_google_shopping


def demand_node(state: LaunchLensCust) -> dict:
    topic = state.product_topic
    try:
        trends = fetch_google_trends.invoke({"product_topic": topic})
        shopping = fetch_google_shopping.invoke({"product_topic": topic})
    except Exception as e:
        trends = {"error": str(e), "timeline": [], "rising_queries": []}
        shopping = {"error": str(e), "shopping_results": []}
    return {"demand_data": {"trends": trends, "shopping": shopping}}
