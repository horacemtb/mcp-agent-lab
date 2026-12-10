import asyncio
from statistics import median
from time import perf_counter

from scripts.task_04_transports import open_http_client
from src.process import client_setup


WARMUP_CALLS = 5
MEASURED_CALLS = 50


async def measure_latency(client):
    durations_ms = []
    async with client.session("main") as session:
        for index in range(WARMUP_CALLS + MEASURED_CALLS):
            start = perf_counter()
            result = await session.call_tool("add", {"a": 2, "b": 3})
            elapsed_ms = (perf_counter() - start) * 1000
            if result.isError or result.content[0].text != "5":
                raise RuntimeError(f"Неожиданный ответ add: {result.content}")
            if index >= WARMUP_CALLS:
                durations_ms.append(elapsed_ms)
    return median(durations_ms)


async def main():
    stdio_ms = await measure_latency(client_setup(include_web_search=False))
    async with open_http_client() as (client, _):
        http_ms = await measure_latency(client)

    print(f"add(2, 3), прогрев {WARMUP_CALLS}, замеров на транспорт {MEASURED_CALLS}")
    print(f"Медиана stdio: {stdio_ms:.2f} мс")
    print(f"Медиана streamable-http: {http_ms:.2f} мс")


if __name__ == "__main__":
    asyncio.run(main())
