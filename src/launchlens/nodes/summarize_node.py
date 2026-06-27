from launchlens.state import LaunchLensCust
from langchain_anthropic import ChatAnthropic
llm=ChatAnthropic(model="claude-haiku-4-5-20251001")

def summarize_node(state:LaunchLensCust):
    messages=state.messages
    if len(messages)>7:
        system_prompt = """You are a market research assistant helping founders evaluate product ideas.
        Summarize the conversation below. Keep: product topic, key findings, user intent, and any verdicts mentioned.
        Remove: greetings, filler, repeated questions.
        Be concise."""

        summary_prompt = f"{system_prompt}\n\nConversation:\n{messages}"
        result = llm.invoke(summary_prompt)
        summary = result.content.strip()

        # fallback if LLM returns empty
        if not summary:
            summary = "No summary available."

        return {"summary": summary}
    return {}

        

