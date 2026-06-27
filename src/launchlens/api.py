import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()  # must be before importing launchlens.graph (nodes construct ChatAnthropic at import time)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from launchlens.graph import graph
from launchlens.topic import extract_product_topic

app = FastAPI(title="LaunchLens API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

WEB_DIR = Path(__file__).parent.parent.parent / "web"


class ChatRequest(BaseModel):
    message: str
    thread_id: str | None = None


class ChatResponse(BaseModel):
    thread_id: str
    product_topic: str | None = None
    analysis: str | None = None
    verdict: str | None = None
    reasoning: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    snapshot = graph.get_state(config)
    product_topic = snapshot.values.get("product_topic") if snapshot.values else None

    if not product_topic:
        extracted = extract_product_topic(req.message)
        if not extracted:
            return ChatResponse(
                thread_id=thread_id,
                analysis=(
                    "Hi! Tell me about a product or business idea you're considering "
                    "launching, and I'll research demand, competition, and pricing to "
                    "give you a Go / No-Go / Niche verdict."
                ),
            )
        product_topic = extracted

    result = graph.invoke(
        {
            "user_query": req.message,
            "product_topic": product_topic,
            "messages": [HumanMessage(content=req.message)],
        },
        config=config,
    )

    return ChatResponse(
        thread_id=thread_id,
        product_topic=product_topic,
        analysis=result.get("analysis"),
        verdict=result.get("verdict"),
        reasoning=result.get("verdict_reasoning"),
    )


# Serve the static chat UI at /
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def index():
    return FileResponse(str(WEB_DIR / "index.html"))
