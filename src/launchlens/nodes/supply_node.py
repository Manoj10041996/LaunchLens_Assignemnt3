from launchlens.state import LaunchLensCust
from launchlens.tools.oxylabs_tools import fetch_amazon_search, fetch_amazon_pricing, fetch_amazon_product


def supply_node(state: LaunchLensCust) -> dict:
    topic = state.product_topic
    try:
        search = fetch_amazon_search.invoke({"product_topic": topic})
        price = fetch_amazon_pricing.invoke({"product_topic": topic})

        # Extract ASIN from first search result to fetch full product details
        results = search.get("search_results", [])
        asin = results[0].get("asin", "") if results else ""
        product = fetch_amazon_product.invoke({"asin": asin}) if asin else {}

    except Exception as e:
        search = {"error": str(e), "search_results": []}
        price = {"error": str(e), "pricing": {}}
        product = {}

    return {"supply_data": {"search": search, "price": price, "product": product}}
