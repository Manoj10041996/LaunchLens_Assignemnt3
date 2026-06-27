from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from launchlens.state import LaunchLensCust

load_dotenv()

llm = ChatAnthropic(model="claude-haiku-4-5-20251001")


def chitchat_node(state: LaunchLensCust) -> dict:
    query = state.user_query
    product = state.product_topic or ""
    summary = state.summary or ""

    prompt = f"""You are LaunchLens, a market intelligence assistant for founders. You only handle greetings, small talk, and check-ins (hi, how are you, thanks, bye, I'm back, etc.).

If the user is asking to learn something, requesting technical information, or asking about topics unrelated to product research, do NOT engage with the topic. Instead reply in 1 sentence: tell them LaunchLens is built for product market research and ask them what product they want to evaluate.

{f"We are discussing: {product}." if product else ""}
{f"Conversation so far: {summary}" if summary else ""}

The founder said: "{query}"

Reply in 1-2 plain sentences. No emojis."""

    result = llm.invoke(prompt)
    return {
        "analysis": result.content,
        "messages": [HumanMessage(content=query)],
    }
