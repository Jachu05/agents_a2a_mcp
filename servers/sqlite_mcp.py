import os
import sys
import asyncio
import sqlite3
from typing import List, Any, Dict
import logging

from fastmcp import FastMCP  # type: ignore


# Use selector loop on Windows to avoid Proactor connection_lost noise
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "db", "demo.sqlite")

mcp = FastMCP("sqlite-mcp")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("mcp.sqlite")

# Suppress noisy Windows Proactor callback traceback when clients disconnect
if sys.platform.startswith("win"):
    class _IgnoreProactorConnReset(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            msg = record.getMessage()
            if "_ProactorBasePipeTransport._call_connection_lost" in msg:
                return False
            if "ConnectionResetError: [WinError 10054]" in msg:
                return False
            return True
    logging.getLogger("asyncio").addFilter(_IgnoreProactorConnReset())


@mcp.tool()
def run_select(sql: str) -> List[Any]:
    """
    Run a SELECT query against the demo SQLite database.

    Available table schemas:
    - products(id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL)

    Known categories in products: phones, audio, peripherals, laptops
    """
    logger.info("run_select sql=%r", sql)
    if not sql.strip().lower().startswith("select"):
        return ["Only SELECT queries are allowed."]
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        logger.info("run_select returned %d rows", len(rows))
        return rows
    finally:
        conn.close()


@mcp.tool()
def describe_schema() -> Dict[str, Any]:
    """
    Return SQLite schema details for the demo DB (tables, columns, views).
    """
    logger.info("describe_schema called")
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        tables = [row[0] for row in cur.fetchall()]
        table_columns: Dict[str, List[str]] = {}
        for t in tables:
            cur.execute(f"PRAGMA table_info('{t}')")
            table_columns[t] = [r[1] for r in cur.fetchall()]

        cur.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='view' AND name NOT LIKE 'sqlite_%'"
        )
        views = {name: sql for name, sql in cur.fetchall()}

        # Helpful hints for agents: list available categories from products, if present
        hints: Dict[str, Any] = {}
        if "products" in table_columns:
            try:
                cur.execute("SELECT DISTINCT category FROM products ORDER BY category")
                categories = [r[0] for r in cur.fetchall()]
                hints["products"] = {"categories": categories}
            except Exception as e:
                # Keep hints optional; just log and continue
                logger.info("describe_schema: could not fetch categories: %r", e)

        logger.info(
            "describe_schema tables=%s views=%s categories=%s",
            list(table_columns.keys()),
            list(views.keys()),
            hints.get("products", {}).get("categories") if hints else None,
        )
        return {"tables": table_columns, "views": views, "hints": hints}
    finally:
        conn.close()


if __name__ == "__main__":
    # Run as MCP stdio server
    mcp.run()


