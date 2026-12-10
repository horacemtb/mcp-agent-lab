import asyncio
import os
import socket
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient
from pydantic import AnyUrl

from src.process import client_setup


HOST = "127.0.0.1"
RESOURCE_URI = AnyUrl("info-excursion://Kyoto-trips")
SERVER_PATH = Path(__file__).resolve().parents[1] / "mcp-server.py"


async def run_experiment(client, transport):
    async with client.session("main") as session:
        result = await session.call_tool("add", {"a": 2, "b": 3})
        if result.isError:
            raise RuntimeError(result.content[0].text)
        resource = (await session.read_resource(RESOURCE_URI)).contents[0]

    total = result.content[0].text
    print(f"\n{transport}\nadd(2, 3) → {total}\nРесурс {resource.uri}\n{resource.text}", flush=True)
    return total, resource.uri, resource.text


async def wait_for_server(process, port):
    loop = asyncio.get_running_loop()
    deadline = loop.time() + 15
    while loop.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"HTTP-сервер завершился с кодом {process.returncode}.")
        try:
            _, writer = await asyncio.open_connection(HOST, port)
        except OSError:
            await asyncio.sleep(0.1)
        else:
            writer.close()
            await writer.wait_closed()
            return
    raise TimeoutError("HTTP-сервер не открыл порт за 15 секунд.")


@asynccontextmanager
async def open_http_client():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]

    url = f"http://{HOST}:{port}/mcp"
    env = {
        **os.environ,
        "IS_STDIO": "False",
        "FASTMCP_HOST": HOST,
        "FASTMCP_PORT": str(port),
        "FASTMCP_STREAMABLE_HTTP_PATH": "/mcp",
    }
    process = subprocess.Popen([sys.executable, str(SERVER_PATH)], env=env)
    try:
        await wait_for_server(process, port)
        client = MultiServerMCPClient({"main": {"transport": "streamable_http", "url": url}})
        yield client, url
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


async def main():
    stdio = await run_experiment(client_setup(include_web_search=False), "stdio")
    async with open_http_client() as (client, url):
        http = await run_experiment(client, f"streamable-http ({url})")
    if stdio != http or stdio[:2] != ("5", RESOURCE_URI):
        raise RuntimeError("Получены разные или неожиданные результаты MCP.")
    print("Результат add и содержимое ресурса совпали в обоих режимах.")


if __name__ == "__main__":
    asyncio.run(main())
