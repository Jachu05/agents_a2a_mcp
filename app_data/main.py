from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
import sys
import asyncio

from agents.data_agent import get_data_agent
from db.init_sqlite import ensure_db as ensure_sqlite
from db.init_vectors import seed_vectors
from pathlib import Path
import json
from langchain_core.tools import Tool, StructuredTool
from fastmcp.client.client import Client  # type: ignore
import logging

# Use selector loop on Windows to avoid Proactor connection_lost noise
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


app = FastAPI(title="Data Agent Server")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("app.data")

# Ensure local stores exist with sample data
# ensure_sqlite()
# seed_vectors()


class DataAgentCallRequest(BaseModel):
    message: str


@app.post("/data-agent/call")
async def data_agent_call(req: DataAgentCallRequest):
    """
    Data agent endpoint: the chat agent calls this to ask the data agent.
    """
    logger.info("POST /data-agent/call message=%r", req.message)
    # Real-world pattern: query remote FastMCP HTTP servers for tools, then call them
    sqlite_url = "http://127.0.0.1:9001/mcp"
    chroma_url = "http://127.0.0.1:9002/mcp"

    async def list_tools(url: str):
        async with Client(url) as client:
            return await client.list_tools()

    def to_langchain_tool(url: str, tool_name: str, description: str):
        async def run(arguments_json: str = "{}") -> str:
            logger.info("Calling MCP tool %s at %s with args_json=%s", tool_name, url, arguments_json)
            args = json.loads(arguments_json) if arguments_json else {}
            # Smooth common argument shapes to match server schemas
            if tool_name == "run_select":
                if isinstance(args, str):
                    args = {"sql": args}
                elif isinstance(args, dict) and "query" in args and "sql" not in args:
                    args = {"sql": args["query"]}
            elif tool_name == "query_similar" and isinstance(args, dict):
                if "text" not in args:
                    if "query" in args:
                        args["text"] = args.pop("query")
                    elif "q" in args:
                        args["text"] = args.pop("q")
                args.setdefault("n_results", 3)
            async with Client(url) as client:
                result = await client.call_tool(tool_name, args)
                logger.info("MCP tool %s returned type=%s", tool_name, type(result).__name__)
                data = getattr(result, "data", None)
                if data is not None:
                    payload = json.dumps(data)
                    logger.info("MCP tool %s data len=%s", tool_name, len(payload))
                    return payload
                structured = getattr(result, "structured_content", None)
                if structured is not None:
                    payload = json.dumps(structured)
                    logger.info("MCP tool %s structured len=%s", tool_name, len(payload))
                    return payload
                payload_list = [c.model_dump() for c in getattr(result, "content", [])]
                payload = json.dumps(payload_list)
                logger.info("MCP tool %s content items=%d", tool_name, len(payload_list))
                return payload

        return StructuredTool.from_function(
            coroutine=run,
            name=tool_name,
            description=description or f"Remote FastMCP tool {tool_name} at {url}",
        )

    tools: list[Tool] = []
    for server_url in (sqlite_url, chroma_url):
        metas = await list_tools(server_url)
        names = [getattr(m, "name", None) or getattr(m, "key", None) or "" for m in metas]
        logger.info("Discovered tools from %s: %s", server_url, [n for n in names if n])
        for meta in metas:
            name = getattr(meta, "name", None) or getattr(meta, "key", None) or ""
            if not name:
                continue
            desc = getattr(meta, "description", None) or ""
            tools.append(to_langchain_tool(server_url, name, desc))

    agent = get_data_agent(tools)
    result = await agent.ainvoke({"messages": [("user", req.message)]})
    messages = result["messages"]
    # Robust extraction of last assistant content
    for m in reversed(messages):
        if isinstance(m, (list, tuple)) and len(m) >= 2:
            answer = str(m[1])
            logger.info("Data agent reply (tuple)=%r", answer)
            return {"answer": answer}
        if isinstance(m, dict) and "content" in m:
            answer = str(m["content"])
            logger.info("Data agent reply (dict)=%r", answer)
            return {"answer": answer}
        content = getattr(m, "content", None)
        if content:
            answer = str(content)
            logger.info("Data agent reply (attr)=%r", answer)
            return {"answer": answer}
    logger.info("Data agent raw result=%r", result)
    return {"answer": str(result)}


@app.get("/health")
def health():
    logger.info("GET /health")
    return {"status": "ok"}





