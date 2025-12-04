## Agents + MCP + A2A Demo

In this repository you will find an agentic chatbot that can answer questions about a small demo product catalog. It uses Agent‑to‑Agent (A2A) calls and the Model Context Protocol (MCP) to reach two local data sources: a relational SQLite database and a Chroma vector store. The chat agent chooses when to consult structured data, semantic search, or both to produce helpful answers.

This project demonstrates:
- A FastAPI chat service backed by a LangGraph ReAct agent.
- Agent-to-Agent (A2A) communication: the primary chat agent calls a secondary agent over HTTP.
- The secondary agent uses MCP tool servers to access two local databases:
  - SQLite (relational)
  - Chroma (vector)

### Architecture


```mermaid
flowchart TD
  subgraph "Chat Server (FastAPI 8000)"
    ChatAPI["POST /chat"]
    ChatAgent["LangGraph ReAct Agent (chat_agent)"]
    ChatAPI --> ChatAgent
  end

  subgraph "Data Server (FastAPI 8001)"
    A2A["POST /data-agent/call"]
    DataAgent["LangGraph ReAct Agent (data_agent)"]
    A2A --> DataAgent
  end

  ChatAgent -- HTTP --> A2A

  subgraph "MCP (FastMCP)"
    SQLiteMCP[SQLite MCP Server]
    ChromaMCP[Chroma MCP Server]
  end

  subgraph "Local Databases"
    SQLiteDB[(SQLite demo.sqlite)]
    ChromaStore[(Chroma vector store)]
  end

  DataAgent -- list_tools + call --> SQLiteMCP
  DataAgent -- list_tools + call --> ChromaMCP

  SQLiteMCP --> SQLiteDB
  ChromaMCP --> ChromaStore
```

### Background: MCP and A2A

- Model Context Protocol (MCP): A standard way for an agent to discover and call external tools over a clean, typed interface. MCP is best when you want precise, reliable, auditable tool calls (e.g., database queries, knowledge lookups, file I/O) exposed as tools that the agent can list and invoke. See:
  - Anthropic announcement: https://www.anthropic.com/news/model-context-protocol
  - MCP organization and specs: https://github.com/modelcontextprotocol
  - FastMCP docs (client and server how‑tos): https://fastmcp.wiki/

- Agent‑to‑Agent (A2A): Direct communication between agents, typically over HTTP or messaging. Use A2A when one agent should delegate work to another agent with a different role, skills, or data access. It’s a good fit for modular architectures, separation of concerns, and composing systems from smaller agent services. Learn more:
  - LangGraph multi‑agent patterns: https://langchain-ai.github.io/langgraph/
  - Microsoft AutoGen (multi‑agent framework): https://microsoft.github.io/autogen/
  - DeepLearning.AI short course (LangGraph, multi‑agent): https://www.deeplearning.ai/short-courses/

When to use which:
- Use MCP when a single agent needs deterministic access to tools/data with well‑defined inputs/outputs.
- Use A2A when you want agents to collaborate, delegate, or isolate responsibilities across services.

### Prerequisites
- Python 3.11+
- `uv` package manager (recommended)

## IMPORTANT!
- Rename "env" file to ".env"
- Update keys in .env file to make the llm works 

### Install uv

Windows (PowerShell):
```powershell
# Install via pip (user-site)
python -m pip install --user uv
# You may need to restart your terminal so that the user Scripts folder is on PATH.
# Verify
uv --version
```

### Install
```bash
uv venv
uv sync
uv pip install -r requirements.txt
```

### Initialize local data

The databases should be included so this step can be skipped.
```bash
uv run python -m db.init_sqlite
uv run python -m db.init_vectors
```

### MCP servers
Run your own FastMCP HTTP servers. The data server discovers tools at runtime using FastMCP client `list_tools()` and executes them via `call_tool()`.

The data server expects these fixed URLs:
- SQLite MCP: `http://127.0.0.1:9001/mcp`
- Chroma MCP: `http://127.0.0.1:9002/mcp`

Run FastMCP servers so they serve HTTP on 9001 and 9002:

```bash
# Terminal 3 - SQLite MCP (HTTP on 9001)
uv run fastmcp run servers/sqlite_mcp.py:mcp --transport http --host 127.0.0.1 --port 9001

# Terminal 4 - Chroma MCP (HTTP on 9002)
uv run fastmcp run servers/chroma_mcp.py:mcp --transport http --host 127.0.0.1 --port 9002
```

If you change ports/hosts, update the fixed URLs in `app_data/main.py`.

See FastMCP docs for running servers and client tool operations: https://fastmcp.wiki/en/clients/tools

### Run the servers
Start the data agent server (port 8001) and the chat server (port 8000) in two terminals:
```bash
# Terminal 1 - Data server
uv run uvicorn app_data.main:app --reload --host 127.0.0.1 --port 8001

# Terminal 2 - Chat server
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health checks:
```bash
curl http://127.0.0.1:8000/health  # chat server
curl http://127.0.0.1:8001/health  # data server
```

Chat:
```bash
curl -X POST http://127.0.0.1:8000/chat -H "content-type: application/json" -d "{\"message\":\"What headphones do we have? Use tools if needed.\"}"
```

Chat (in powershell):
```bash
Invoke-WebRequest -Uri "http://127.0.0.1:8000/chat" -Method Post -Headers @{ "Content-Type" = "application/json" } -Body '{"message":"What headphones do we have? Use tools if needed."}' -UseBasicParsing | Select-Object -ExpandProperty Content   
```

Chat (in powershell):
```bash
Invoke-RestMethod -Uri "http://127.0.0.1:8000/chat" -Method Post -Headers @{ "Content-Type" = "application/json" } -Body '{"message":"What do you think about sony products that you have and at what price?"}'            
```

### Sample prompts to demo capabilities
- Database only (SQLite via MCP):
  - "List all headphones you have with their prices."
  - "Show all products from Sony with price and stock."
- Vector store only (Chroma via MCP):
  - "Find passages about noise‑cancelling headphones."
  - "What are the pros and cons mentioned about over‑ear vs in‑ear?"
- Combine both (use DB facts + vector context):
  - "Compare Sony vs Bose headphones you have, include prices and summarize reviews."
  - "Which of your budget headphones are most often described as comfortable?"

### How it works
- `app/main.py` exposes `/chat` (chat server).
- `app_data/main.py` exposes `/data-agent/call` (data server).
- Chat agent (`agents/chat_agent.py`) uses `create_react_agent` and has a single tool `ask_data_agent` that performs an HTTP call to the data server `/data-agent/call`.
- Data agent (`agents/data_agent.py`) builds a ReAct agent each request using tools discovered from your FastMCP servers:
  - It calls `list_tools()` on both servers and converts the returned tools into LangChain tools, as documented here: https://fastmcp.wiki/en/clients/tools
- MCP servers are implemented in `servers/sqlite_mcp.py` and `servers/chroma_mcp.py`; run them as separate FastMCP HTTP servers.

### Notes
- The vector store uses a very small, deterministic hashing embedding to avoid large model downloads, suitable for local demos only.
- Replace the model in `agents/*` with your preferred provider and model as needed.


