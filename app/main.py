from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
import os
import logging
import sys
import asyncio

# Use selector loop on Windows to avoid Proactor connection_lost noise
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from agents.chat_agent import get_chat_agent


app = FastAPI(title="Agents + MCP + A2A Demo")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("app.chat")

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


@app.post("/chat")
async def chat(req: ChatRequest):
    """
    Chat endpoint backed by a LangGraph ReAct agent.
    The primary agent may call the secondary agent via A2A to fetch data.
    """
    logger.info("POST /chat received message=%r session_id=%r", req.message, req.session_id)
    agent = get_chat_agent()
    # For a simple demo, we run synchronously
    result = await agent.ainvoke({"messages": [("user", req.message)]})
    messages = result["messages"]
    # Robust extraction of last assistant content
    for m in reversed(messages):
        if isinstance(m, (list, tuple)) and len(m) >= 2:
            logger.info("Agent reply (tuple)=%r", m[1])
            return {"answer": str(m[1])}
        if isinstance(m, dict) and "content" in m:
            logger.info("Agent reply (dict)=%r", m["content"])
            return {"answer": str(m["content"])}
        content = getattr(m, "content", None)
        if content:
            logger.info("Agent reply (attr)=%r", content)
            return {"answer": str(content)}

    logger.info("Agent raw result=%r", result)
    return {"answer": str(result)}


@app.get("/health")
def health():
    logger.info("GET /health")
    return {"status": "ok"}

