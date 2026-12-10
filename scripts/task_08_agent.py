import asyncio

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, hook_config
from langchain_core.messages import AIMessage, HumanMessage
from loguru import logger

from scripts.task_01_prompt import ORIGINAL_PROMPT
from src.process import client_setup, get_tools_used, model_setup


PARIS_URI = "info-excursion://Paris-trips"
KYOTO_URI = "info-excursion://Kyoto-trips"
WEATHER_URI = "entry-weather-example://weather-letter"


class ExperimentMiddleware(AgentMiddleware):
    def __init__(self, resources):
        self.resource_uris = tuple(resources)

    @hook_config(can_jump_to=["end"])
    async def abefore_agent(self, state, runtime):
        message = state["messages"][-1]
        logger.info("Вход: {!r}", message.content)
        logger.info("Ресурсы в контексте: {}", ", ".join(self.resource_uris) or "—")
        if not isinstance(message, HumanMessage) or not isinstance(message.content, str):
            return None

        text = message.content.strip()
        if not text:
            logger.info("Ввод отклонён: запрос пустой.")
            return {"messages": [AIMessage(content="Введите непустой запрос.")], "jump_to": "end"}
        if text != message.content:
            logger.info("Вход после удаления пробелов по краям: {!r}", text)
            return {"messages": [message.model_copy(update={"content": text})]}
        return None

    async def aafter_agent(self, state, runtime):
        answer = state["messages"][-1]
        logger.info("Инструменты: {}", get_tools_used(state))
        logger.info("Ответ: {}", answer.content)


async def run_case(model, title, request, instructions, *, tools=(), resources=None):
    resources = resources or {}
    context = "\n\n".join(f"{uri}\n{text}" for uri, text in resources.items())
    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=f"{instructions}\n\n{context}" if context else instructions,
        middleware=[ExperimentMiddleware(resources)],
    )
    logger.info("Эксперимент: {}", title)
    response = await agent.ainvoke({"messages": [("user", request)]})
    answer = response["messages"][-1]
    if not answer.content or answer.response_metadata.get("finish_reason") == "length":
        raise RuntimeError(f"Получен пустой или неполный ответ в эксперименте «{title}».")


async def main():
    client = client_setup(include_web_search=False)
    model = model_setup()
    model.extra_body = {"reasoning": {"enabled": False}}
    logger.info("Модель OpenRouter: {}", model.model_name)

    topic = "Радуга"
    prompt = await client.get_prompt("main", "explain_topic", arguments={"topic": topic})
    templates = (
        ("Исходный шаблон", ORIGINAL_PROMPT.format(topic=topic)),
        ("Шаблон из MCP", prompt[0].content),
    )
    for title, template in templates:
        await run_case(model, title, f"Объясни тему «{topic}».", f"Отвечай по-русски.\n{template}")

    blobs = await client.get_resources("main", uris=[PARIS_URI, KYOTO_URI, WEATHER_URI])
    resources = {str(blob.metadata["uri"]): blob.as_string() for blob in blobs}
    resource_question = (
        "Куда вести экскурсию после Лувра? Куда идти после осмотра храма в Киото? "
        "Как дословно начинается сообщение о погоде?"
    )
    resource_instructions = (
        "Ответь по-русски на каждый вопрос только по ресурсам ниже. "
        "Если для какого-то вопроса данных нет, прямо скажи об этом."
    )
    await run_case(
        model, "Один ресурс", resource_question, resource_instructions,
        resources={PARIS_URI: resources[PARIS_URI]},
    )
    await run_case(model, "Три ресурса", resource_question, resource_instructions, resources=resources)

    tools = {tool.name: tool for tool in await client.get_tools(server_name="main")}
    await run_case(
        model, "Математика", "  Сложи 12 и -5 с помощью add и назови результат.  ",
        "Для вычисления вызови add и сообщи его результат по-русски.", tools=[tools["add"]],
    )
    await run_case(
        model, "Погода", "Какая сейчас погода в Paris? Вызови get_weather.",
        "Вызови get_weather. Начни ответ дословно с приветствия из ресурса, затем сообщи данные инструмента.",
        tools=[tools["get_weather"]], resources={WEATHER_URI: resources[WEATHER_URI]},
    )
    await run_case(model, "Пустой ввод", "   ", "Ответь пользователю по-русски.")


if __name__ == "__main__":
    asyncio.run(main())
