import os
from langchain_core.tools import tool
from dotenv import load_dotenv
import serpapi

load_dotenv()

client = serpapi.Client(api_key=os.getenv("SERPAPI_API_KEY"))


# ── Slim helpers (keep only what the LLM needs) ───────────────────────────────

def _slim_trends(raw: dict) -> dict:
    iot = raw.get("interest_over_time", {})
    timeline = iot.get("timeline_data", [])[-10:]
    rising = raw.get("related_queries", {}).get("rising", [])[:5]
    return {
        "timeline": [
            {"date": t.get("date"), "value": t.get("values", [{}])[0].get("extracted_value")}
            for t in timeline
        ],
        "rising_queries": [q.get("query") for q in rising],
    }


def _slim_shopping(raw: list) -> list:
    return [
        {
            "title": item.get("title"),
            "price": item.get("price"),
            "rating": item.get("rating"),
            "reviews": item.get("reviews"),
            "source": item.get("source"),
        }
        for item in raw[:5]
    ]


def _slim_news(raw: list) -> list:
    return [
        {
            "title": item.get("title"),
            "snippet": item.get("snippet", "")[:200],
            "date": item.get("date"),
        }
        for item in raw[:5]
    ]


# ── LangChain tools ───────────────────────────────────────────────────────────

@tool
def fetch_google_trends(product_topic: str) -> dict:
    """
    Fetch Google Trends data for a product topic.
    Use this to understand if consumer interest is rising, stable, or declining.
    Returns interest over time (last 10 data points) and top rising search queries.
    Input: product name or category (e.g. 'stainless steel water bottle India')
    """
    try:
        results = client.search({"engine": "google_trends", "q": product_topic})
        return _slim_trends(results.as_dict())
    except Exception as e:
        return {"error": str(e), "timeline": [], "rising_queries": []}


@tool
def fetch_google_shopping(product_topic: str) -> dict:
    """
    Fetch Google Shopping results for a product topic.
    Use this to find current market prices, competing products, and retailers.
    Returns top 5 products with title, price, rating, and store name.
    Input: product name or category (e.g. 'insulated water bottle under 1500')
    """
    try:
        results = client.search({"engine": "google_shopping", "q": product_topic})
        raw = results.as_dict().get("shopping_results", [])
        return {"shopping_results": _slim_shopping(raw)}
    except Exception as e:
        return {"error": str(e), "shopping_results": []}


@tool
def fetch_google_news(product_topic: str) -> dict:
    """
    Fetch recent Google News articles for a product topic.
    Use this to identify competitor launches, market shifts, recalls, or new opportunities.
    Returns top 5 recent headlines with snippets and publication dates.
    Input: product name or category (e.g. 'water bottle market India 2025')
    """
    try:
        results = client.search({"engine": "google_news", "q": product_topic})
        raw = results.as_dict().get("news_results", [])
        return {"news_results": _slim_news(raw)}
    except Exception as e:
        return {"error": str(e), "news_results": []}
