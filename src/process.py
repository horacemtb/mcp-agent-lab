import sys
from pathlib import Path

from langchain_core.messages import ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from loguru import logger

from src.utils.secrets import OPENROUTER_API_KEY

def get_tools_used(response):
    """
    Извлекает информацию об инструментах, использованных в ответе агента.
    """
    tools = []
    for m in response["messages"]:
        if isinstance(m, ToolMessage):
            tools.append({
                "name": m.name,         
                "result": m.content,   
                "tool_call_id": m.tool_call_id 
            })
    return tools

async def get_resource_content(client, uri):
    """Читает текстовый ресурс по точному URI."""
    resources = await client.get_resources("main", uris=uri)
    for resource in resources:
        if str(resource.metadata["uri"]) == uri:
            content = resource.as_string()
            logger.info("Прочитан ресурс {} ({}):\n{}", uri, resource.mimetype, content)
            return content
    raise RuntimeError(f"Не получено содержимое ресурса {uri}")


def client_setup(include_web_search=True):
    server_path = Path(__file__).resolve().parents[1] / "mcp-server.py"
    connections = {
        "main": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(server_path)],
            # Агенту нужен stdio независимо от IS_STDIO в .env.
            "env": {"IS_STDIO": "True"},
        }
    }
    if include_web_search:
        connections["web_search"] = {
            "transport": "stdio",
            "command": "uvx",
            "args": ["duckduckgo-mcp-server"],
        }
    return MultiServerMCPClient(connections)

def model_setup():
    model = ChatOpenAI(
        model="nvidia/nemotron-3.5-super-vl:free",
        base_url="https://openrouter.ai/api/v1",
        temperature=0.1,
        api_key=OPENROUTER_API_KEY,
        max_tokens=1000,
        timeout=30)
    return model
