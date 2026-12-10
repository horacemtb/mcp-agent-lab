import asyncio

from langchain_core.messages import HumanMessage
from langchain_mcp_adapters.prompts import load_mcp_prompt
from mcp.shared.exceptions import McpError

from src.process import client_setup, model_setup


ORIGINAL_PROMPT = (
    "Can you explain {topic} in a beginner friendly manner with simple wordings "
    "and no technical jargon. Include Concept & Examples."
)
TOPICS = ("Радуга", "Затухание градиента в глубоких нейросетях", "")


async def show_answer(model, label, messages):
    print(f"\n{label}\n{messages[0].content}", flush=True)
    answer = await model.ainvoke(
        [("system", "Отвечай по-русски."), *messages],
        extra_body={"reasoning": {"enabled": False}},
    )
    if not answer.content or answer.response_metadata.get("finish_reason") == "length":
        raise RuntimeError("Модель вернула пустой или неполный ответ.")
    print(f"Ответ модели:\n{answer.content}")
    if answer.usage_metadata:
        print(f"Выходных токенов: {answer.usage_metadata['output_tokens']}")


async def main():
    client = client_setup(include_web_search=False)
    model = model_setup()
    print(f"Модель OpenRouter: {model.model_name}", flush=True)

    async with client.session("main") as session:
        for topic in TOPICS:
            print(f"\nТема: {topic!r}")
            original = [HumanMessage(content=ORIGINAL_PROMPT.format(topic=topic))]
            current = await load_mcp_prompt(session, "explain_topic", arguments={"topic": topic})
            await show_answer(model, "Исходный шаблон (сохранённый текст)", original)
            await show_answer(model, "Текущий шаблон (MCP)", current)

        try:
            await load_mcp_prompt(session, "explain_topic", arguments={})
        except McpError as error:
            if "Missing required arguments" not in error.error.message:
                raise
            print(f"\nОтсутствует topic: {error.error.message}")
        else:
            raise RuntimeError("MCP принял запрос без обязательного аргумента topic.")


if __name__ == "__main__":
    asyncio.run(main())
