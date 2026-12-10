import argparse
import asyncio

from langchain.agents import create_agent
from langchain_core.messages import AIMessage
from loguru import logger

from src.process import get_tools_used, get_resource_content, model_setup, client_setup


async def main():
    client = client_setup(include_web_search=False)
    tools = await client.get_tools()
    kyoto_note = await get_resource_content(client, "info-excursion://Kyoto-trips")
    model = model_setup()
    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=f"Ответь по заметке о Киото. Для подсчёта слов используй count_words.\n\n{kyoto_note}",
    )
    request = (
        "На какую улицу по заметке о Киото ведёт маршрут после осмотра храма? "
        "Вызови count_words для фразы для подсчёта из заметки без кавычек "
        "и сообщи число слов."
    )
    logger.info("Модель OpenRouter: {}", model.model_name)
    logger.info("Запрос: {}", request)
    response = await agent.ainvoke({"messages": [("user", request)]})
    for message in response["messages"]:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                logger.info("Вызов инструмента {}: {}", call["name"], call["args"])
    logger.info("Результаты инструментов: {}", get_tools_used(response))
    logger.info("Итоговый ответ: {}", response["messages"][-1].content)


async def run_examples():
    # Инициализация клиента и модели
    client = client_setup()
    model = model_setup()
    
    # Используем инструменты, предоставленные сервером
    tools = await client.get_tools()
    logger.info(f"Доступные инструменты: {tools}")
    
    weather_prompt = await get_resource_content(client, "entry-weather-example://weather-letter")
    
    agent = create_agent(
        model=model,
        tools = tools,
        system_prompt=f'Ты - ассистент, который может использовать инструменты для выполнения задач. Если выбран инструмент по погоде - get_weather, то используй приветствие: {weather_prompt}. Если нужна актуальная информация из интернета, используй инструмент search, а чтобы прочитать найденную страницу - fetch_content.',
    )
    math_response = await agent.ainvoke(
    {"messages": [("user", "сколько будет 2 + 2?")]}
)
    weather_response = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "Какая сегодня погода в Yekaterinburg?"}]}
    )
    search_response = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "Найди в интернете, какие последние новости про Model Context Protocol"}]}
    )
    logger.info(f'Ответ по математике: {math_response["messages"][-1].content}\n')
    logger.info(f'Использованные инструменты: {get_tools_used(math_response)}\n')
    
    logger.info(f'Ответ по погоде: {weather_response["messages"][-1].content}\n')
    logger.info(f'Использованные инструменты: {get_tools_used(weather_response)}\n')

    logger.info(f'Ответ из интернета: {search_response["messages"][-1].content}\n')
    logger.info(f'Использованные инструменты: {get_tools_used(search_response)}\n')

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--examples", action="store_true", help="Запустить примеры с математикой, погодой и поиском")
    args = parser.parse_args()
    asyncio.run(run_examples() if args.examples else main())
