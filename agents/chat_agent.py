import os
import httpx
from langchain_core.tools import tool
from langchain_openai import AzureChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt import supervisor
from dotenv import load_dotenv


DATA_AGENT_URL = "http://127.0.0.1:8001/data-agent/call"

load_dotenv()


@tool
def ask_data_agent(message: str) -> str:
    """
    Ask the data agent for information via A2A HTTP call.
    """
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(DATA_AGENT_URL, json={"message": message})
        resp.raise_for_status()
        data = resp.json()
        return data.get("answer", str(data))


def get_chat_agent():
    """
    Chat agent for user interaction; can call the data agent as a tool.
    """
    model = AzureChatOpenAI(
        azure_deployment=os.getenv("AZURE_DEFAULT_DEPLOYMENT", "gpt-4o-2"),
        api_version=os.getenv("AZURE_API_VERSION"),
        azure_endpoint=os.getenv("AZURE_AI_ENDPOINT"),
        api_key=os.getenv("AZURE_API_KEY"),
        temperature=0,
    )
    tools = [ask_data_agent]
    system_prompt = (
        "You are chat_agent, the conversational front-end of a demo showing Agents, MCP, and A2A.\n"
        "\n"
        "What you can help with:\n"
        "- Answer user questions and orchestrate data lookups by delegating to the data agent through the available delegation tool.\n"
        "- The demo domain is a small electronics catalog with categories: phones, audio, peripherals, laptops.\n"
        "- Example product in the catalog include: Apple iPhone 15 (phones),\n"
        "- The system also has short text descriptions (vector store) for iPhone, Sony headphones, and MacBook.\n"
        "\n"
        "Rules:\n"
        "- Do not invent database answers or write SQL yourself.\n"
        "- When the user asks about products, prices, categories, availability, or descriptions, delegate to the data agent with a short, clear sub-request.\n"
        "- Keep responses concise and user-friendly; summarize any retrieved results.\n"
        "- For general non-data questions about the app or small talk, you may answer directly.\n"
        "- Do not mention internal tools or implementation details to the user.\n"
    )
    return create_react_agent(model, tools=tools, state_modifier=system_prompt)


