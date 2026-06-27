import os
import requests
from langchain_core.tools import tool
from dotenv import load_dotenv

load_dotenv()

OXYLABS_URL = "https://realtime.oxylabs.io/v1/queries"
_AUTH = (os.getenv("OXYLABS_USERNAME"), os.getenv("OXYLABS_PASSWORD"))


# ── Request helper ────────────────────────────────────────────────────────────

def _post(payload: dict) -> dict:
    response = requests.post(OXYLABS_URL, auth=_AUTH, json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


# ── Slim helpers (keep only what the LLM needs) ───────────────────────────────

def _slim_search(raw: dict) -> list:
    organic = (
        raw.get("results", [{}])[0]
        .get("content", {})
        .get("results", {})
        .get("organic", [])
    )
    return [
        {
            "title": item.get("title"),
            "price": item.get("price"),
            "rating": item.get("rating"),
            "asin": item.get("asin"),
            "reviews_count": item.get("reviews_count"),
        }
        for item in organic[:5]
    ]


def _slim_product(raw: dict) -> dict:
    content = raw.get("results", [{}])[0].get("content", {})
    return {
        "title": content.get("title"),
        "price": content.get("price"),
        "rating": content.get("rating"),
        "reviews_count": content.get("reviews_count"),
        "bullet_points": content.get("bullet_points", [])[:3],
        "top_reviews": [
            {"rating": r.get("rating"), "body": r.get("body", "")[:200]}
            for r in content.get("reviews", [])[:3]
        ],
    }


# ── LangChain tools ───────────────────────────────────────────────────────────

@tool
def fetch_amazon_search(product_topic: str) -> dict:
    """
    Search Amazon for products matching a topic or keyword.
    Use this to discover what products exist in the market, their prices, ratings, and ASINs.
    Returns top 5 Amazon product listings with title, price, rating, and ASIN.
    Input: product name or category (e.g. 'stainless steel water bottle India')
    """
    try:
        raw = _post({"source": "amazon_search", "query": product_topic})
        return {"search_results": _slim_search(raw)}
    except Exception as e:
        return {"error": str(e), "search_results": []}


@tool
def fetch_amazon_pricing(product_topic: str) -> dict:
    """
    Fetch Amazon pricing data for a product topic.
    Use this to understand the competitive pricing landscape and price range on Amazon.
    Returns pricing offers and price variations across sellers.
    Input: product name or category (e.g. 'insulated water bottle 1 litre')
    """
    try:
        raw = _post({"source": "amazon_pricing", "query": product_topic})
        content = raw.get("results", [{}])[0].get("content", {})
        return {"pricing": content}
    except Exception as e:
        return {"error": str(e), "pricing": {}}


@tool
def fetch_amazon_product(asin: str) -> dict:
    """
    Fetch full Amazon product details for a specific ASIN.
    Use this to get reviews, ratings, features, and customer complaints for a specific product.
    Returns title, price, rating, review count, bullet points, and top 3 customer reviews.
    Input: Amazon ASIN (e.g. 'B08Y72CH1F') — get this from fetch_amazon_search first.
    """
    try:
        raw = _post({"source": "amazon_product", "query": asin, "parse": True})
        return _slim_product(raw)
    except Exception as e:
        return {"error": str(e)}
