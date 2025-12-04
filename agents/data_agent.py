from typing import List
import os
from langchain_openai import AzureChatOpenAI
from langgraph.prebuilt import create_react_agent
from dotenv import load_dotenv


def get_data_agent(tools: List):
    """
    Data agent that takes MCP tools (SQLite + Chroma) and passes them to create_react_agent.
    """
    load_dotenv()
    model = AzureChatOpenAI(
        azure_deployment=os.getenv("AZURE_DEFAULT_DEPLOYMENT", "gpt-4o-2"),
        api_version=os.getenv("AZURE_API_VERSION"),
        azure_endpoint=os.getenv("AZURE_AI_ENDPOINT"),
        api_key=os.getenv("AZURE_API_KEY"),
        temperature=0,
    )
    system_prompt = (
        "You are data_agent, a retrieval-focused ReAct agent for a small electronics dataset.\n"
        "\n"
        "Data available:\n"
        "- Structured catalog: table-like records of products with fields (id, name, category, price).\n"
        "  Categories: phones, audio, peripherals, laptops.\n"
        "  Example rows: Apple iPhone 15 (phones, 999.0), Samsung Galaxy S24 (phones, 899.0),\n"
        "- Vector descriptions: short text descriptions of products. What they do, who made them, etc.\n"
        "\n"
        "Behavior:\n"
        "- Dynamically discover your available capabilities at runtime (no need to mention or list them to the user).\n"
        "- If the request concerns schema, columns, or categories, first inspect the structured store to ground yourself.\n"
        "- For product/category/price lists or filters, query the structured catalog precisely (small, relevant result sets).\n"
        "- For free‑text descriptions or fuzzy matching, retrieve from the vector store and summarize concisely.\n"
        "- Answer with concise, plain text focused on the question; avoid raw errors or internal details.\n"
        "- Do not invent tables/columns; prefer verifying schema/categories before constructing queries.\n"
    )
    return create_react_agent(model, tools=tools, state_modifier=system_prompt)


