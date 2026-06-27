"""
Utility to extract a product topic from a free-form founder query.
Returns None if the query is not product-related.
"""

import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

load_dotenv()

_llm = ChatAnthropic(model="claude-haiku-4-5-20251001")


def extract_product_topic(user_query: str) -> str:
    """
    Extract a short product name/category from the founder's question.
    Returns empty string if the query is not product-related.
    """
    result = _llm.invoke(
        f"""You are a product query detector.

If the query is about launching, researching, or evaluating a product or business idea, 
extract the core product name in 3-6 words and reply with ONLY that product name.

If the query is not about a product (e.g. greetings, random questions, off-topic), 
reply with exactly: NONE

Query: {user_query}"""
    )
    extracted = result.content.strip()
    return "" if extracted.upper() == "NONE" else extracted
