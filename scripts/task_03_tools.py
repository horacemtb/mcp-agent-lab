import asyncio

from src.process import client_setup


ADD_CASES = (
    {"a": 2, "b": 3},
    {"a": -4, "b": 7},
    {"a": -2, "b": -3},
    {"a": "2", "b": "3"},
    {"a": "два", "b": 3},
)
WEATHER_CITIES = ("Paris", "PARIS", "paris", "Yekaterinburg", "Qzxvnmwpl")


async def show_result(session, tool_name, arguments):
    print(f"\n{tool_name}({arguments})", flush=True)
    result = await session.call_tool(tool_name, arguments)
    label = "Ошибка MCP" if result.isError else "Результат"
    print(f"{label}: {result.content[0].text}", flush=True)


async def main():
    client = client_setup(include_web_search=False)
    async with client.session("main") as session:
        for arguments in ADD_CASES:
            await show_result(session, "add", arguments)
        for city in WEATHER_CITIES:
            await show_result(session, "get_weather", {"city": city})


if __name__ == "__main__":
    asyncio.run(main())
