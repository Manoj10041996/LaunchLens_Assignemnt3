from launchlens.state import LaunchLensCust
from launchlens.tools.serpapi_tools import fetch_google_news


def news_node(state: LaunchLensCust) -> dict:
    topic = state.product_topic
    try:
        news = fetch_google_news.invoke({"product_topic": topic})
    except Exception as e:
        news = {"error": str(e), "news_results": []}
    return {"news_data": news}
