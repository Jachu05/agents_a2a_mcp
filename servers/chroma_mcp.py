import os
import sys
import asyncio
from typing import List, Tuple, Any, Dict
from fastmcp import FastMCP  # type: ignore
import logging

# Hard-disable Chroma telemetry before any Chroma import occurs downstream
os.environ.setdefault("ANONYMIZED_TELEMETRY", "false")
os.environ.setdefault("CHROMA_ANONYMIZED_TELEMETRY", "false")
os.environ.setdefault("CHROMADB_TELEMETRY", "false")
os.environ.setdefault("CHROMA_TELEMETRY_ENABLED", "false")
os.environ.setdefault("CHROMA_TELEMETRY_IMPLEMENTATION", "noop")
os.environ.setdefault("POSTHOG_DISABLED", "true")

# Ensure project root is importable when running via `fastmcp run path:app`
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from db.vector_utils import ChromaWrapper


# Use selector loop on Windows to avoid Proactor connection_lost noise
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "db", "chroma_store")
os.makedirs(CHROMA_DIR, exist_ok=True)

mcp = FastMCP("chroma-mcp")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("mcp.chroma")
# Silence noisy PostHog telemetry loggers from Chroma
for _name in ("chromadb.telemetry", "chromadb.telemetry.product.posthog", "posthog"):
    _logger = logging.getLogger(_name)
    _logger.setLevel(logging.CRITICAL)
    _logger.propagate = False


@mcp.tool()
def upsert_document(id: str, text: str) -> str:
    """
    Upsert a single document into the vector store.
    """
    logger.info("upsert_document id=%r text_len=%d", id, len(text or ""))
    chroma = ChromaWrapper(CHROMA_DIR)
    chroma.upsert([id], [text])
    logger.info("upsert_document ok id=%r", id)
    return "ok"


@mcp.tool()
def query_similar(text: str, n_results: int = 3) -> List[Tuple[str, float]]:
    """
    Query nearest neighbors for the given text.
    Use this tool to search for information about some producs of iPhone, Mac book and Sony headphones.
    """
    logger.info("query_similar text_len=%d n_results=%d", len(text or ""), n_results)
    chroma = ChromaWrapper(CHROMA_DIR)
    results = chroma.query(text, n_results=n_results)
    logger.info("query_similar results=%d", len(results))
    return results


if __name__ == "__main__":
    mcp.run()


